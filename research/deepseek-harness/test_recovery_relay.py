"""Join the actual local relay and recovery; no model dispatch."""
from contextlib import ExitStack, closing
import http.client
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from native_comparison import BufferedClient
from repository_relay import RepositoryBudget, repository_server
from reviewer_telemetry import Recorder
from review_recovery import recover_run, digest
from smoke import serve
from test_repository_relay import request
from test_review_recovery import RAW, SRC, fixture


class Provider:
    def __init__(self):
        self.requests = []
        self.errors = []

    def next(self, body):
        self.requests.append(body)
        return {"content": RAW}, "stop"


class RecoveryRelayTests(unittest.TestCase):
    def run_case(self, mode):
        with tempfile.TemporaryDirectory() as td, ExitStack() as stack:
            root = Path(td)
            provider = Provider()
            interrupted = []
            def interrupt(raw):
                if mode != "upstream":
                    return None
                interrupted.append(raw)
                # Full JSON body and stop marker, but never a complete SSE terminal.
                return b"data: " + json.dumps({"choices": [{"index": 0,
                    "delta": {"content": RAW}, "finish_reason": "stop"}]}).encode() + b"\n\n"
            upstream = serve(provider, interrupt=interrupt)
            rec = Recorder()
            budget = RepositoryBudget(rec, output_cap=65536, max_requests=1)
            relay = repository_server(budget, root, mock_port=upstream.server_port,
                                      transport_retries=0)
            for server in (upstream, relay):
                thread = threading.Thread(target=server.serve_forever, daemon=True)
                thread.start()
                stack.callback(server.server_close)
                stack.callback(thread.join, 3)
                stack.callback(server.shutdown)
            body = request("unused")
            body["messages"] = json.loads(fixture()[1])["messages"]
            calls = []
            if mode == "downstream":
                def fail(client, buffered):
                    self.assertTrue(client.row["stream_done"])
                    self.assertEqual(len(list(root.glob("*/provider-final.json"))), 1)
                    calls.append("write failure after journal")
                    raise BrokenPipeError("controlled client write failure")
                stack.enter_context(patch.object(BufferedClient, "deliver", fail))
            with closing(http.client.HTTPConnection("127.0.0.1", relay.server_port, timeout=10)) as c:
                c.request("POST", "/v1/chat/completions", body=json.dumps(body).encode())
                with c.getresponse() as r:
                    r.read()
            relay.shutdown()
            self.assertEqual(len(rec.calls), 1)
            self.assertEqual(len(provider.requests) + len(interrupted), 1)
            self.assertFalse(provider.errors)
            self.assertEqual(len(budget.requests), 1)
            turn, = root.iterdir()
            wire, raw, tb = [(turn / f).read_bytes() for f in (
                "provider-request.json", "provider-response.sse", "wire-terminal.json")]
            t = json.loads(tb)
            reservation = json.loads((turn / "dispatch-reservation.json").read_bytes())
            self.assertEqual(reservation["wire_sha256"], digest(wire))
            final = turn / "provider-final.json"
            record = json.loads(final.read_bytes()) if final.exists() else {}
            receipt = dict(t, id=turn.name, request_sha256=digest(wire),
                           terminal_sha256=digest(tb), response_bytes=len(raw),
                           final_sha256=record.get("final_sha256"))
            original = {"status": "INCOMPLETE" if mode != "normal" else "COMPLETED",
                        "turns": [receipt]}
            result = recover_run(original, lambda _: (wire, raw, tb),
                                 sources=SRC, targets=set(SRC), root="/repo")
            self.assertFalse(result["review_complete"])
            self.assertFalse(result["continuation_allowed"])
            self.assertEqual(result["semantic_adjudication"], "PENDING")
            self.assertEqual(result["billing_status"], "NOT_RECONCILED")
            if mode == "upstream":
                self.assertFalse(t["stream_done"])
                self.assertFalse(final.exists())
                self.assertEqual(result["disposition"], "NO_FINAL_LOCAL")
            else:
                self.assertTrue(t["stream_done"])
                self.assertEqual(result["original_final"], RAW)
                self.assertEqual(result["disposition"], "RECOVERED_REVIEW")
                self.assertEqual(t["downstream_delivery"], "FAILED" if mode == "downstream" else "WRITTEN")
            self.assertEqual(len(calls), int(mode == "downstream"))

    def test_normal(self):
        self.run_case("normal")

    def test_upstream_disconnect_before_done(self):
        self.run_case("upstream")

    def test_downstream_failure_after_durable_final(self):
        self.run_case("downstream")
