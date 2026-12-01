"""Loopback regression tests for hard body deadlines (no external traffic)."""
import http.client
import http.server
from pathlib import Path
import socket
import sys
import threading
import time
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "deepseek-harness"))
from stream_evidence import StreamEvidence, read_sse
from wire_debug import CapturedResponse
from candidate import read_hard_deadline

DATA = b'data: {"choices":[{"index":0,"delta":{"content":"ok"},"finish_reason":"stop"}]}\n\n'
DONE = b'data: [DONE]\n\n'
DEADLINE = .08
DELAY = .36


class Capture:
    def __init__(self):
        self.raw = bytearray()

    def append(self, data):
        self.raw.extend(data)


def run(case, reader, idle=.8, budget=DEADLINE):
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            try:
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.end_headers()
                if case == "late-line":
                    time.sleep(DELAY)
                self.wfile.write(DATA)
                self.wfile.flush()
                if case == "late-eof":
                    time.sleep(DELAY)
                elif case == "trickle":
                    for _ in range(12):
                        self.wfile.write(b":")
                        self.wfile.flush()
                        time.sleep(.03)
                elif case == "partial":
                    self.wfile.write(b"data: {")
                    self.wfile.flush()
                    time.sleep(DELAY)
                elif case in ("normal", "late-line"):
                    self.wfile.write(DONE)
                    self.wfile.flush()
            except OSError:
                pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    worker = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": .01})
    worker.start()
    conn = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=idle)
    capture = Capture()
    evidence = StreamEvidence({})
    try:
        conn.request("GET", "/")
        with conn.sock.dup() as cancellation_socket:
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
    return read_hard_deadline(response, evidence, cancellation_socket, deadline)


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


if __name__ == "__main__":
    unittest.main()
