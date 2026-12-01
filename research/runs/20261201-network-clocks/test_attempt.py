"""Actual loopback HTTP witnesses for phase and attempt clocks."""
import http.client
import http.server
from pathlib import Path
import sys
import ssl
import subprocess
import tempfile
import threading
import time
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "deepseek-harness"))
sys.path.insert(0, str(ROOT / "runs/20261201-network-deadline"))

from candidate import cancellation_handle
from stream_evidence import StreamEvidence
from wire_debug import CapturedResponse
from attempt import Bound, get_headers, read_body

DATA = b'data: {"choices":[{"index":0,"delta":{"content":"ok"},"finish_reason":"stop"}]}\n\n'
DONE = b'data: [DONE]\n'


class Capture:
    def __init__(self):
        self.data = bytearray()

    def append(self, data):
        self.data.extend(data)


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_):
        # Suppress only the local test server's request log.
        pass

    def do_GET(self):
        try:
            self.send_fixture()
        except OSError:
            # Expected when the client cancels an outstanding request.
            pass

    def send_fixture(self):
        case = self.server.case
        if case == "header-drip":
            self.wfile.write(b"HTTP/1.0 200 OK\r\n")
            self.wfile.flush()
            for _ in range(12):
                time.sleep(.035)
                self.wfile.write(b"X-Pulse: x\r\n")
                self.wfile.flush()
            self.wfile.write(b"\r\n")
            return
        if case == "header-idle":
            time.sleep(.45)
        if case == "shared":
            time.sleep(.12)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        self.wfile.write(DATA)
        self.wfile.flush()
        if case == "body-after-header":
            time.sleep(.25)
        if case in ("shared", "body-timeout", "body-idle"):
            time.sleep(.45)
        if case != "early-eof":
            self.wfile.write(DONE)
            self.wfile.flush()


def trial(case, *, total=1.5, header=.15, body=.6, idle=.3, tls=None):
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.case = case
    if tls is not None:
        server.socket = tls[0].wrap_socket(server.socket, server_side=True)
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": .01})
    thread.start()
    if tls is None:
        conn = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=idle)
    else:
        conn = http.client.HTTPSConnection("127.0.0.1", server.server_port, timeout=idle, context=tls[1])
    capture = Capture()
    evidence = StreamEvidence({})
    start = time.monotonic()
    stop = start + total
    response = None
    outcome = "INCOMPLETE"
    try:
        conn.request("GET", "/")
        with cancellation_handle(conn.sock) as handle:
            bound = Bound.choose(stop, time.monotonic() + header, "HEADER")
            try:
                response = get_headers(conn, handle, bound)
                bound = Bound.choose(stop, time.monotonic() + body, "BODY")
                list(read_body(CapturedResponse(response, capture), evidence, handle, bound))
                if evidence.done:
                    outcome = "COMPLETE"
            except TimeoutError as exc:
                outcome = str(exc)
    finally:
        elapsed = time.monotonic() - start
        if response is not None:
            response.close()
        conn.close()
        server.shutdown()
        server.server_close()
        thread.join()
    return outcome, elapsed, bytes(capture.data), evidence.done


class AttemptTests(unittest.TestCase):
    def test_header_drip_cannot_renew_absolute_header_clock(self):
        result, elapsed, raw, done = trial("header-drip")
        self.assertEqual((result, raw, done), ("HEADER_TIMEOUT", b"", False))
        self.assertLess(elapsed, .29)

    def test_header_idle_distinct_from_absolute_header_clock(self):
        result, elapsed, _, done = trial("header-idle", header=.9, idle=.08)
        self.assertEqual((result, done), ("HEADER_IDLE", False))
        self.assertLess(elapsed, .25)

    def test_total_budget_shared_by_header_and_body(self):
        result, elapsed, raw, done = trial("shared", total=.24, header=.8, body=.8, idle=.7)
        self.assertEqual((result, raw, done), ("TOTAL_TIMEOUT", DATA, False))
        self.assertLess(elapsed, .4)

    def test_body_deadline_before_total(self):
        result, elapsed, raw, done = trial("body-timeout", body=.12, idle=.7)
        self.assertEqual((result, raw, done), ("BODY_TIMEOUT", DATA, False))
        self.assertLess(elapsed, .3)

    def test_body_idle_distinct_from_body_deadline(self):
        result, elapsed, raw, done = trial("body-idle", body=.8, idle=.08)
        self.assertEqual((result, raw, done), ("BODY_IDLE", DATA, False))
        self.assertLess(elapsed, .25)

    def test_total_precedence_when_bounds_equal(self):
        self.assertEqual(Bound.choose(10, 10, "HEADER").kind, "TOTAL_TIMEOUT")

    def test_complete_preserves_exact_payload(self):
        result, _, raw, done = trial("normal")
        self.assertEqual((result, raw, done), ("COMPLETE", DATA + DONE, True))

    def test_early_eof_does_not_become_success(self):
        result, _, raw, done = trial("early-eof")
        self.assertEqual((result, raw, done), ("INCOMPLETE", DATA, False))


    def test_header_watchdog_retired_before_body(self):
        result, _, raw, done = trial("body-after-header", header=.08, idle=.7)
        self.assertEqual((result, raw, done), ("COMPLETE", DATA + DONE, True))

    def test_total_expires_during_header_drip(self):
        result, elapsed, raw, done = trial("header-drip", total=.12, header=.8)
        self.assertEqual((result, raw, done), ("TOTAL_TIMEOUT", b"", False))
        self.assertLess(elapsed, .29)


class TLSAttemptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = tempfile.TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        cert = str(Path(directory.name) / "cert.pem")
        key = str(Path(directory.name) / "key.pem")
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048",
                        "-nodes", "-days", "1", "-subj", "/CN=127.0.0.1",
                        "-addext", "subjectAltName=IP:127.0.0.1",
                        "-keyout", key, "-out", cert], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        server = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        server.load_cert_chain(cert, key)
        cls.tls = server, ssl.create_default_context(cafile=cert)

    def test_tls_header_drip_cancelled(self):
        result, elapsed, raw, done = trial("header-drip", tls=self.tls)
        self.assertEqual((result, raw, done), ("HEADER_TIMEOUT", b"", False))
        self.assertLess(elapsed, .35)

    def test_tls_total_budget_shared_by_header_and_body(self):
        result, elapsed, raw, done = trial("shared", total=.30, header=.8,
                                           body=.8, idle=.7, tls=self.tls)
        self.assertEqual((result, raw, done), ("TOTAL_TIMEOUT", DATA, False))
        self.assertLess(elapsed, .48)

    def test_tls_header_watchdog_retired_before_body(self):
        result, _, raw, done = trial("body-after-header", header=.15, idle=.7,
                                      tls=self.tls)
        self.assertEqual((result, raw, done), ("COMPLETE", DATA + DONE, True))
