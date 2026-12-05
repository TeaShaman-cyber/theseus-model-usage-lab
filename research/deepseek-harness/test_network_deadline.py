"""Loopback controls for opt-in native relay response clocks."""
from contextlib import contextmanager
import http.client
import http.server
import hashlib
import json
import os
from pathlib import Path
import ssl
import subprocess
import tempfile
import threading
import time
import unittest

from test_connection_ownership import DATA, make_handler
from network_deadline import NetworkDeadlines
from response_journal import ResponseJournal
from wire_debug import WireDebug

PREFIX = DATA.split(b"data: [DONE]")[0]


class Provider(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_):
        # Do not log synthetic traffic.
        pass

    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        self.server.requests += 1
        try:
            self.send_fixture()
        except OSError:
            # Expected after deadline cancellation.
            pass

    def send_fixture(self):
        case = self.server.case
        if case == "header":
            self.wfile.write(b"HTTP/1.0 200 OK\r\n")
            self.wfile.flush()
            for _ in range(12):
                time.sleep(.035)
                self.wfile.write(b"X-Pulse: x\r\n")
                self.wfile.flush()
            self.wfile.write(b"\r\n")
            return
        if case == "chunk":
            self.send_chunk_fixture()
            return
        if case == "shared":
            time.sleep(.12)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        if case == "normal":
            self.wfile.write(DATA)
            return
        self.wfile.write(PREFIX)
        self.wfile.flush()
        if case == "partial-done":
            self.wfile.write(b"data: [DONE]")
            return
        time.sleep(.45)

    def send_chunk_fixture(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Transfer-Encoding", "chunked")
        self.end_headers()
        self.wfile.write(f"{len(PREFIX):x}\r\n".encode() + PREFIX + b"\r\n")
        self.wfile.write(b"20\r\ndata: [DONE]")
        self.wfile.flush()
        time.sleep(.45)




@contextmanager
def local_provider(case, tls=None):
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), Provider) as server:
        server.case, server.requests = case, 0
        if tls is not None:
            server.socket = tls.wrap_socket(server.socket, server_side=True)
        thread = threading.Thread(target=server.serve_forever,
                                  kwargs={"poll_interval": .01})
        thread.start()
        try:
            yield server
        finally:
            server.shutdown()
            thread.join()


def trial(case, *, enabled=True, header=.15, body=.15, total=.8):
    with local_provider(case) as server:
        relay = make_handler(server, False)
        relay.send_error = lambda *_: None
        if enabled:
            # Explicit supervisor policy only; no provider default changed.
            relay.server.network_deadlines = NetworkDeadlines(
                header=header, body=body, total=total)
        start = time.monotonic()
        relay.do_POST()
        elapsed = time.monotonic() - start
        return relay.row, relay.wfile.getvalue(), elapsed, server.requests


class NativeDeadlineTests(unittest.TestCase):
    def test_header_drip_expires(self):
        row, output, elapsed, requests = trial("header")
        self.assertEqual((row["outcome"], output, requests), ("timeout", b"", 1))
        self.assertEqual(row["network_timeout_kind"], "HEADER_TIMEOUT")
        self.assertLess(elapsed, .30)

    def test_late_eof_expires(self):
        row, output, elapsed, requests = trial("body")
        self.assertEqual((row["outcome"], output, requests), ("timeout", b"", 1))
        self.assertFalse(row["stream_done"])
        self.assertEqual(row["network_timeout_kind"], "BODY_TIMEOUT")
        self.assertLess(elapsed, .30)

    def test_total_budget_not_renewed_after_headers(self):
        row, output, elapsed, requests = trial("shared", header=.8, body=.8, total=.24)
        self.assertEqual((row["outcome"], output, requests), ("timeout", b"", 1))
        self.assertEqual(row["network_timeout_kind"], "TOTAL_TIMEOUT")
        self.assertLess(elapsed, .40)

    def test_normal_exact_payload(self):
        for enabled in (False, True):
            with self.subTest(enabled=enabled):
                row, output, _, requests = trial("normal", enabled=enabled)
                self.assertEqual((row["outcome"], output, requests), ("stop", DATA, 1))

    def test_partial_terminal_not_accepted(self):
        for enabled in (False, True):
            with self.subTest(enabled=enabled):
                row, output, _, requests = trial("partial-done", enabled=enabled)
                self.assertEqual((row["outcome"], output, requests), ("transport_error", b"", 1))
                self.assertFalse(row["stream_done"])

    def test_invalid_policy(self):
        for value in (0, -1, True, float("nan"), float("inf")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                NetworkDeadlines(value, 1, 1)


def capture_trial(case, server_context=None, client_context=None):
    with tempfile.TemporaryDirectory() as d, local_provider(case, server_context) as server:
        path = Path(d)
        fd = os.open(d, os.O_RDONLY | os.O_DIRECTORY)
        try:
            relay = make_handler(server, False)
            relay.send_error = lambda *_: None
            if client_context is not None:
                relay.upstream = http.client.HTTPSConnection(
                    "127.0.0.1", server.server_port, timeout=1, context=client_context)
            relay.server.budget.arm = "packet"
            relay.server.budget.plain = True
            relay.server.network_deadlines = NetworkDeadlines(.3, .15, .8)
            relay.server.response_journal = ResponseJournal(fd, "a"*64)
            relay.server.wire_debug = WireDebug(fd)
            relay.do_POST()
            raw = (path/"provider-response.sse").read_bytes()
            terminal = json.loads((path/"wire-terminal.json").read_text())
            return relay.row, raw, terminal, (path/"provider-final.json").exists(), server.requests
        finally:
            os.close(fd)


class CaptureDeadlineTests(unittest.TestCase):
    def assert_partial(self, result):
        row, raw, terminal, saved, requests = result
        self.assertEqual((row["outcome"], row["stream_done"], saved, requests),
                         ("timeout", False, False, 1))
        self.assertEqual(raw, PREFIX + b"data: [DONE]")
        self.assertEqual(terminal["network_timeout_kind"], "BODY_TIMEOUT")
        self.assertEqual(terminal["response_sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(terminal["bytes"], len(raw))

    def test_chunk_custody(self):
        self.assert_partial(capture_trial("chunk"))

    def test_normal_custody(self):
        row, raw, terminal, saved, requests = capture_trial("normal")
        self.assertEqual((row["outcome"], raw, saved, requests), ("stop", DATA, True, 1))
        self.assertEqual(terminal["response_sha256"], hashlib.sha256(raw).hexdigest())

    def test_verified_tls_chunk_custody(self):
        with tempfile.TemporaryDirectory() as directory:
            cert = str(Path(directory)/"cert.pem")
            key = str(Path(directory)/"key.pem")
            subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048",
                            "-nodes", "-days", "1", "-subj", "/CN=127.0.0.1",
                            "-addext", "subjectAltName=IP:127.0.0.1",
                            "-keyout", key, "-out", cert], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            server = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            server.load_cert_chain(cert, key)
            client = ssl.create_default_context(cafile=cert)
            self.assert_partial(capture_trial("chunk", server, client))


class WatchdogCleanupTests(unittest.TestCase):
    def test_timer_is_joined_on_normal_and_exception_exit(self):
        import socket
        from network_deadline import Watchdog
        for fail in (False, True):
            left, right = socket.socketpair()
            with self.subTest(fail=fail), left, right:
                guard = Watchdog(left, time.monotonic()+1, "BODY_TIMEOUT")
                if fail:
                    with self.assertRaises(RuntimeError), guard:
                        raise RuntimeError("synthetic caller error")
                else:
                    with guard:
                        pass  # Successful early exit must retire the watchdog.
                self.assertFalse(guard.timer.is_alive())
                left.sendall(b"x")
                self.assertEqual(right.recv(1), b"x")
