"""Loopback regression tests for hard body deadlines (no external traffic)."""
import http.client
import http.server
from pathlib import Path
import socket
import ssl
import subprocess
import tempfile
import sys
import threading
import time
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "deepseek-harness"))
from stream_evidence import StreamEvidence, read_sse
from wire_debug import CapturedResponse
from candidate import cancellation_handle, read_preserving_deadline

DATA = b'data: {"choices":[{"index":0,"delta":{"content":"ok"},"finish_reason":"stop"}]}\n\n'
DONE = b'data: [DONE]\n\n'
DEADLINE = .08
DELAY = .36


class Capture:
    def __init__(self):
        self.raw = bytearray()

    def append(self, data):
        self.raw.extend(data)


def run(case, reader, idle=.8, budget=DEADLINE, *, chunked=False, tls=None):
    class Handler(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1" if chunked else "HTTP/1.0"

        def body(self, data):
            if chunked:
                data = f"{len(data):x}\r\n".encode() + data + b"\r\n"
            self.wfile.write(data)
            self.wfile.flush()
        def log_message(self, *_):
            pass

        def do_GET(self):
            try:
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                if chunked:
                    self.send_header("Transfer-Encoding", "chunked")
                    self.send_header("Connection", "close")
                self.end_headers()
                if case == "late-line":
                    time.sleep(DELAY)
                self.body(DATA)
                if case == "late-eof":
                    time.sleep(DELAY)
                elif case == "trickle":
                    for _ in range(12):
                        self.body(b":")
                        time.sleep(.03)
                elif case == "partial":
                    self.body(b"data: {")
                    time.sleep(DELAY)
                elif case in ("split-chunk", "split-done", "broken-chunk"):
                    # Advertise 32 bytes but transmit only a partial body.
                    partial = b"data: [DONE]" if case == "split-done" else b"data: {"
                    self.wfile.write(b"20\r\n" + partial)
                    self.wfile.flush()
                    if case != "broken-chunk":
                        time.sleep(DELAY)
                    return
                elif case in ("normal", "late-line"):
                    self.body(DONE)
                if chunked:
                    self.wfile.write(b"0\r\n\r\n")
                    self.wfile.flush()
            except OSError:
                pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    if tls is not None:
        server.socket = tls[0].wrap_socket(server.socket, server_side=True)
    worker = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": .01})
    worker.start()
    if tls is None:
        conn = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=idle)
    else:
        conn = http.client.HTTPSConnection("127.0.0.1", server.server_port, timeout=idle, context=tls[1])
    capture = Capture()
    evidence = StreamEvidence({})
    try:
        conn.request("GET", "/")
        with cancellation_handle(conn.sock) as cancellation_socket:
            response = conn.getresponse()
            with response:
                start = time.monotonic()
                outcome = "INCOMPLETE"
                try:
                    list(reader(CapturedResponse(response, capture), evidence,
                                cancellation_socket, start + budget))
                    if evidence.done:
                        outcome = "COMPLETE"
                except TimeoutError:
                    outcome = "TIMEOUT"
                except http.client.HTTPException:
                    outcome = "ERROR"
                elapsed = time.monotonic() - start
        return outcome, elapsed, bytes(capture.raw), evidence.done
    finally:
        conn.close()
        server.shutdown()
        server.server_close()
        worker.join()


def original(response, evidence, _socket, deadline):
    return read_sse(response, evidence, deadline=deadline)


def candidate(response, evidence, cancellation_socket, deadline):
    return read_preserving_deadline(response, evidence, cancellation_socket, deadline)


class HardDeadlineTests(unittest.TestCase):
    def assert_cancelled(self, case, prefix=b""):
        outcome, elapsed, raw, done = run(case, candidate)
        self.assertEqual(outcome, "TIMEOUT")
        self.assertLess(elapsed, .25, (case, elapsed))
        self.assertFalse(done)
        self.assertTrue(raw.startswith(prefix), (case, raw))
        return raw

    def test_late_line_interrupts_blocking_read(self):
        self.assertEqual(self.assert_cancelled("late-line"), b"")

    def test_late_eof_is_timeout_not_incomplete(self):
        self.assertEqual(self.assert_cancelled("late-eof", DATA), DATA)

    def test_trickle_without_newline_cannot_extend_deadline(self):
        self.assert_cancelled("trickle", DATA)

    def test_partial_line_prefix_remains_in_capture(self):
        self.assertEqual(self.assert_cancelled("partial", DATA), DATA + b"data: {")

    def test_complete_stream_unchanged(self):
        outcome, _, raw, done = run("normal", candidate)
        self.assertEqual((outcome, raw, done), ("COMPLETE", DATA + DONE[:-1], True))

    def test_early_eof_still_incomplete(self):
        outcome, _, raw, done = run("eof", candidate)
        self.assertEqual((outcome, raw, done), ("INCOMPLETE", DATA, False))

    def test_earlier_idle_timeout_still_effective(self):
        outcome, elapsed, raw, done = run("late-line", candidate, idle=.04, budget=.8)
        self.assertEqual((outcome, raw, done), ("TIMEOUT", b"", False))
        self.assertLess(elapsed, .25)


class ChunkCustodyTests(unittest.TestCase):
    def test_partial_chunk_preserved_on_deadline(self):
        outcome, elapsed, raw, done = run("split-chunk", candidate, chunked=True)
        self.assertEqual((outcome, raw, done), ("TIMEOUT", DATA + b"data: {", False))
        self.assertLess(elapsed, .25)

    def test_partial_done_not_accepted(self):
        outcome, _, raw, done = run("split-done", candidate, chunked=True)
        self.assertEqual((outcome, raw, done), ("TIMEOUT", DATA + b"data: [DONE]", False))

    def test_truncated_chunk_before_deadline_retained_not_success(self):
        outcome, _, raw, done = run("broken-chunk", candidate, chunked=True)
        self.assertEqual((outcome, raw, done), ("ERROR", DATA + b"data: {", False))

    def test_complete_chunked_stream_preserves_terminal_boundary(self):
        outcome, _, raw, done = run("normal", candidate, chunked=True)
        self.assertEqual((outcome, raw, done), ("COMPLETE", DATA + DONE[:-1], True))


class TLSDeadlineTests(unittest.TestCase):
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

    def test_https_complete(self):
        outcome, _, raw, done = run("normal", candidate, tls=self.tls)
        self.assertEqual((outcome, raw, done), ("COMPLETE", DATA + DONE[:-1], True))

    def test_https_partial_chunk_cancelled_and_preserved(self):
        outcome, elapsed, raw, done = run("split-chunk", candidate, chunked=True, tls=self.tls)
        self.assertEqual((outcome, raw, done), ("TIMEOUT", DATA + b"data: {", False))
        self.assertLess(elapsed, .25)


if __name__ == "__main__":
    unittest.main()
