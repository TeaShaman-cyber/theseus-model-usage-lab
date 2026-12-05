"""Loopback-only retry controls; each provider counts requests and effects."""
from contextlib import contextmanager, closing
import http.client
import http.server
from itertools import product
import socket
import threading
import unittest

from admission import execute, Request, decision


PAYLOAD = Request("/review", b"fixed synthetic request")


class Provider(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_):
        # Suppress local test access logs only.
        pass

    def do_POST(self):
        self.server.bodies.append(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.effects += int(self.server.apply)
        if self.server.status is None:
            self.close_connection = True
            self.connection.shutdown(socket.SHUT_RDWR)
            return
        self.send_response(self.server.status)
        self.send_header("Content-Length", "0")
        self.end_headers()


@contextmanager
def provider(status=200, apply=True):
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), Provider) as server:
        server.status, server.apply = status, apply
        server.bodies, server.effects = [], 0
        worker = threading.Thread(target=server.serve_forever,
                                  kwargs={"poll_interval": .01})
        worker.start()
        try:
            yield server
        finally:
            server.shutdown()
            worker.join()


@contextmanager
def refused_port():
    # Keep the port reserved but not listening, avoiding races with a bind.
    with closing(socket.socket()) as sock:
        sock.bind(("127.0.0.1", 0))
        yield sock.getsockname()[1]


def factory(ports):
    sequence = iter(ports)
    return lambda remaining: http.client.HTTPConnection(
        "127.0.0.1", next(sequence), timeout=min(remaining, .3))


class AdmissionTests(unittest.TestCase):
    def test_refused_connect_can_use_second_reserved_attempt(self):
        with refused_port() as refused, provider() as server:
            result = execute(PAYLOAD, factory([refused, server.server_port]), deadline_seconds=1)
            self.assertEqual((result.outcome, result.starts, result.dispatches, result.status),
                             ("RESPONSE_OBSERVED", 2, 1, 200))
            self.assertEqual(server.bodies, [PAYLOAD.body])

    def test_no_retry_after_ambiguous_dispatch_even_if_effect_absent(self):
        for applied in (False, True):
            with self.subTest(applied=applied), provider(None, applied) as server:
                result = execute(PAYLOAD, factory([server.server_port]*2), deadline_seconds=1)
                self.assertEqual((result.outcome, result.starts, result.dispatches),
                                 ("AMBIGUOUS", 1, 1))
                self.assertEqual(server.bodies, [PAYLOAD.body])
                self.assertEqual(server.effects, int(applied))

    def test_http_status_is_not_retry_authority(self):
        for status in (200, 429, 503):
            with self.subTest(status=status), provider(status) as server:
                result = execute(PAYLOAD, factory([server.server_port]*2), deadline_seconds=1)
                self.assertEqual((result.outcome, result.starts, result.dispatches, result.status),
                                 ("RESPONSE_OBSERVED", 1, 1, status))
                self.assertEqual(server.bodies, [PAYLOAD.body])

    def test_two_failed_connects_exhaust_start_budget(self):
        with refused_port() as refused:
            result = execute(PAYLOAD, factory([refused]*2), deadline_seconds=1)
            self.assertEqual((result.outcome, result.starts, result.dispatches),
                             ("EXHAUSTED", 2, 0))

    def test_shared_deadline_expiry_blocks_first_start(self):
        result = execute(PAYLOAD, factory([]), deadline_seconds=0)
        self.assertEqual((result.outcome, result.starts, result.dispatches), ("EXPIRED", 0, 0))

    def test_deadline_is_not_renewed_before_retry(self):
        with refused_port() as refused:
            clock = iter((0., 0., 0., 2.))
            result = execute(PAYLOAD, factory([refused]), deadline_seconds=1,
                             clock=lambda: next(clock))
        self.assertEqual((result.outcome, result.starts, result.dispatches), ("EXPIRED", 1, 0))

    def test_exhaustive_admission_truth_table(self):
        for phase, starts, remaining in product(
                ("READY", "NOT_SENT", "AMBIGUOUS", "RESPONSE_OBSERVED", "UNKNOWN"),
                range(4), (-1, 0, 1)):
            with self.subTest(phase=phase, starts=starts, remaining=remaining):
                expected = phase in ("READY", "NOT_SENT") and starts < 2 and remaining > 0
                self.assertEqual(decision(phase, starts, remaining), expected)

    def test_deadline_expiry_after_connect_prevents_dispatch(self):
        with provider() as server:
            clock = iter((0., 0., 0., 2.))
            result = execute(PAYLOAD, factory([server.server_port]), deadline_seconds=1,
                             clock=lambda: next(clock))
            self.assertEqual((result.outcome, result.starts, result.dispatches),
                             ("EXPIRED", 1, 0))
            self.assertEqual(server.bodies, [])

    def test_non_whitelisted_connect_error_does_not_retry(self):
        class TimedOut(http.client.HTTPConnection):
            def connect(self):
                raise TimeoutError("synthetic pre-dispatch failure")

        result = execute(PAYLOAD, lambda remaining: TimedOut("127.0.0.1", timeout=remaining),
                         deadline_seconds=1)
        self.assertEqual((result.outcome, result.starts, result.dispatches),
                         ("CONNECT_FAILED", 1, 0))

    def test_same_exception_after_dispatch_does_not_retry(self):
        class RefusedOnSend(http.client.HTTPConnection):
            def request(self, *args, **kwargs):
                raise ConnectionRefusedError("synthetic dispatch boundary failure")

        with provider() as server:
            result = execute(PAYLOAD, lambda remaining: RefusedOnSend(
                "127.0.0.1", server.server_port, timeout=remaining), deadline_seconds=1)
            self.assertEqual((result.outcome, result.starts, result.dispatches),
                             ("AMBIGUOUS", 1, 1))
            self.assertEqual(server.bodies, [])

    def test_invalid_budget_is_rejected(self):
        for value in (float("nan"), float("inf"), -1):
            with self.subTest(value=value), self.assertRaises(ValueError):
                execute(PAYLOAD, factory([]), deadline_seconds=value)
