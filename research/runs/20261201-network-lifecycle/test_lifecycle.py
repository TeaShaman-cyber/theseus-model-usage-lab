"""Original relay exercised against real local HTTP, with explicit fault hooks."""
from contextlib import nullcontext
import http.client
import http.server
import io
from pathlib import Path
import socket
import sys
import threading
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "deepseek-harness"))
from native_comparison import ComparisonHandler
from candidate import resource_scope

DATA = (b'data: {"choices":[{"index":0,"delta":{"content":"ok"},'
        b'"finish_reason":"stop"}]}\n\ndata: [DONE]\n')
TAIL = b": not yet received\n"


class RecorderFailure(RuntimeError):
    pass


class FaultyCalls(list):
    def append(self, value):
        raise RecorderFailure("synthetic recorder failure")


class Provider(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *_):
        # Only the synthetic local server's ordinary request log is suppressed.
        pass

    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        self.server.requests += 1
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        extra = b"" if self.server.drained else TAIL
        self.send_header("Content-Length", str(len(DATA + extra)))
        if self.server.detached:
            self.send_header("Connection", "close")
            self.close_connection = True
        self.end_headers()
        self.wfile.write(DATA)
        self.wfile.flush()
        self.server.inspect.wait(2)
        self.connection.settimeout(.15)
        try:
            self.server.peer = "EOF" if not self.connection.recv(1) else "DATA"
        except (TimeoutError, socket.timeout):
            self.server.peer = "STILL_OPEN"
        except ConnectionResetError:
            self.server.peer = "RESET"
        finally:
            self.close_connection = True
            self.server.observed.set()


class TrackingConnection(http.client.HTTPConnection):
    def __init__(self, port, owner):
        super().__init__("127.0.0.1", port, timeout=1)
        self.owner = owner
        self.observed_response = None
        if owner is not None:
            owner.callback(self.close)

    def getresponse(self):
        response = super().getresponse()
        # Keep a reference until the explicit postcondition check; do not rely on GC.
        self.observed_response = response
        if self.owner is not None:
            self.owner.callback(response.close)
        return response


class Relay(ComparisonHandler):
    def admitted_payload(self):
        return b"{}", self.row

    def provider_payload(self, payload):
        return payload

    def provider_connection(self):
        return self.upstream

    def provider_path(self):
        return "/"

    def begin_stream(self):
        # Isolate downstream network delivery; use the real buffered writer.
        pass


def make_handler(provider, owner, fault):
    relay = object.__new__(Relay)
    calls = FaultyCalls() if fault else []
    budget = SimpleNamespace(arm="file", allowed_paths={}, observer=SimpleNamespace(calls=calls))
    relay.server = SimpleNamespace(budget=budget, fixture_repo=None, provider_key="loopback-only")
    relay.row = {"http": None, "tools": []}
    relay.wfile = io.BytesIO()
    relay.upstream = TrackingConnection(provider.server_port, owner)
    return relay


def observe(relay, provider, failure):
    response = relay.upstream.observed_response
    local = dict(response_closed=response.isclosed(), connection_closed=relay.upstream.sock is None)
    provider.inspect.set()
    if not provider.observed.wait(2):
        raise RuntimeError("no peer observation")
    return dict(**local, peer=provider.peer, requests=provider.requests,
                recorder_failure=failure, output_exact=relay.wfile.getvalue() == DATA,
                done=relay.row["stream_done"])


def trial(*, detached=False, fault=False, drained=False, managed=False):
    provider = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Provider)
    provider.detached, provider.drained = detached, drained
    provider.inspect, provider.observed = threading.Event(), threading.Event()
    provider.requests = 0
    worker = threading.Thread(target=provider.serve_forever, kwargs={"poll_interval": .01})
    worker.start()
    relay = None
    failure = False
    try:
        try:
            with resource_scope() if managed else nullcontext() as owner:
                relay = make_handler(provider, owner, fault)
                relay.do_POST()
        except RecorderFailure:
            failure = True
        return observe(relay, provider, failure)
    finally:
        if relay is not None:
            if relay.upstream.observed_response is not None:
                relay.upstream.observed_response.close()
            relay.upstream.close()
        provider.inspect.set()
        provider.shutdown()
        provider.server_close()
        worker.join()


class LifecycleTests(unittest.TestCase):
    def assert_released(self, result):
        self.assertTrue(result["response_closed"], result)
        self.assertTrue(result["connection_closed"], result)
        self.assertIn(result["peer"], ("EOF", "RESET"), result)
        self.assertEqual(result["requests"], 1)
        self.assertTrue(result["done"] and result["output_exact"])

    def test_detached_response_released_even_before_http_end(self):
        self.assert_released(trial(detached=True, managed=True))

    def test_recorder_fault_does_not_skip_release(self):
        result = trial(fault=True, managed=True)
        self.assertTrue(result["recorder_failure"])
        self.assert_released(result)

    def test_drained_original_control(self):
        self.assert_released(trial(detached=True, drained=True))

    def test_attached_original_control(self):
        self.assert_released(trial())

    def test_detached_original_counterexample(self):
        result = trial(detached=True)
        self.assertFalse(result["response_closed"])
        self.assertTrue(result["connection_closed"])
        self.assertEqual(result["peer"], "STILL_OPEN")

    def test_recorder_original_counterexample(self):
        result = trial(fault=True)
        self.assertTrue(result["recorder_failure"])
        self.assertFalse(result["connection_closed"])
        self.assertFalse(result["response_closed"])
        self.assertEqual(result["peer"], "STILL_OPEN")
