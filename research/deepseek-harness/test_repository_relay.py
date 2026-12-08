"""Large multi-turn requests through the actual relay, not a bypass."""
import hashlib
from contextlib import closing
import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path
from reviewer_telemetry import Recorder
from smoke import MODEL, serve
from repository_relay import repository_server, RepositoryBudget, REQUEST_BYTES


class Provider:
    def __init__(self):
        self.errors = []
        self.requests = []

    def next(self, body):
        self.requests.append(body)
        return {"content":"ok"}, "stop"


def request(content):
    return {"model":MODEL,"stream":True,"max_tokens":65536,
            "thinking":{"type":"enabled"},"reasoning_effort":"low",
            "messages":[{"role":"user","content":content}],
            "tools":[{"type":"function","function":{"name":n}} for n in ("read","grep","glob")]}


class RepositoryRelayTests(unittest.TestCase):
    def test_large_context_exact_custody_and_duplicate_blocked(self):
        with tempfile.TemporaryDirectory() as tmp:
            provider = Provider()
            upstream = serve(provider,request_limit=REQUEST_BYTES)
            self.addCleanup(upstream.server_close)
            budget = RepositoryBudget(Recorder(), output_cap=65536)
            relay = repository_server(budget, Path(tmp), mock_port=upstream.server_port)
            self.addCleanup(relay.server_close)
            for server in (upstream, relay):
                thread = threading.Thread(target=server.serve_forever,daemon=True)
                thread.start()
                self.addCleanup(thread.join,3)
                self.addCleanup(server.shutdown)
            body = request("контекст " * 30000)
            raw = json.dumps(body,ensure_ascii=False).encode()
            self.assertGreater(len(raw),65536)
            def post():
                with closing(http.client.HTTPConnection("127.0.0.1",relay.server_port,timeout=10)) as c:
                    c.request("POST","/v1/chat/completions",body=raw)
                    with c.getresponse() as r:
                        return r.status,r.read()
            self.assertIn(b"data: [DONE]",post()[1])
            self.assertEqual(len(provider.requests),1)
            self.assertEqual(provider.requests[0]["messages"],body["messages"])
            turns = list(Path(tmp).iterdir())
            self.assertEqual(len(turns),1)
            self.assertEqual((turns[0]/"native-request.json").read_bytes(),raw)
            wire=(turns[0]/"provider-request.json").read_bytes()
            self.assertEqual(json.loads(wire),provider.requests[0])
            self.assertEqual(hashlib.sha256(wire).hexdigest(),
                             json.loads((turns[0]/"dispatch-reservation.json").read_bytes())["wire_sha256"])
            self.assertGreaterEqual(post()[0],400)
            self.assertEqual(len(provider.requests),1)
            self.assertEqual(len(budget.observer.context_events),1)

    def test_context_projection_records_only_metadata_for_admitted_requests(self):
        with tempfile.TemporaryDirectory() as tmp:
            provider = Provider()
            upstream = serve(provider, request_limit=REQUEST_BYTES)
            self.addCleanup(upstream.server_close)
            recorder = Recorder()
            budget = RepositoryBudget(recorder, output_cap=65536)
            relay = repository_server(budget, Path(tmp), mock_port=upstream.server_port)
            self.addCleanup(relay.server_close)
            for server in (upstream, relay):
                thread = threading.Thread(target=server.serve_forever, daemon=True)
                thread.start()
                self.addCleanup(thread.join, 3)
                self.addCleanup(server.shutdown)

            def post(messages):
                body = request("unused")
                body["messages"] = messages
                raw = json.dumps(body, ensure_ascii=False).encode()
                with closing(http.client.HTTPConnection("127.0.0.1", relay.server_port, timeout=10)) as c:
                    c.request("POST", "/v1/chat/completions", body=raw)
                    with c.getresponse() as response:
                        return response.status, response.read()

            first = [{"role": "system", "content": "PRIVATE_SYSTEM"},
                     {"role": "user", "content": "PRIVATE_TASK_ONE"}]
            second = [{"role": "system", "content": "PRIVATE_SYSTEM"},
                      {"role": "user", "content": "PRIVATE_TASK_TWO"}]
            self.assertIn(b"data: [DONE]", post(first)[1])
            self.assertIn(b"data: [DONE]", post(second)[1])
            context_events = getattr(recorder, "context_events", [])
            self.assertEqual(len(context_events), 2)
            events = [event["attributes"] for event in context_events]
            self.assertEqual(events[0]["reviewer.request_index"], 1)
            self.assertEqual(events[1]["reviewer.request_index"], 2)
            self.assertEqual(events[1]["reviewer.context.common_prefix_message_count"], 1)
            self.assertEqual(events[1]["reviewer.context.changed_suffix_message_count"], 1)
            self.assertNotIn("PRIVATE_", json.dumps(context_events))
            self.assertEqual([call["request_index"] for call in recorder.calls], [1, 2])
            self.assertEqual(len(provider.requests), 2)

    def test_large_final_text_saved_without_old_one_mib_cap(self):
        from repository_relay import RepositoryHandler
        from response_journal import ResponseJournal
        import os
        with tempfile.TemporaryDirectory() as tmp:
            fd = os.open(tmp,os.O_RDONLY|os.O_DIRECTORY)
            self.addCleanup(os.close,fd)
            journal = ResponseJournal(fd,"a"*64,advertised_tools=True,
                                      final_limit=RepositoryHandler.request_limit)
            content = "x" * (1024*1024+1)
            events = [{"choices":[{"index":0,"delta":{"content":content}}]}]
            journal.save({"http":200,"stream_done":True,"finish":"stop","tools":["read"]},
                         events,b"{}")
            self.assertEqual(json.loads((Path(tmp)/"provider-final.json").read_bytes())["final_content"],content)

    def test_snapshot_rejects_symlink_and_git_metadata(self):
        from repository_relay import validate_snapshot
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"file.py").write_text("pass")
            validate_snapshot(root)
            (root/"link").symlink_to("/etc/passwd")
            with self.assertRaises(ValueError):
                validate_snapshot(root)
            (root/"link").unlink()
            (root/".git").mkdir()
            with self.assertRaises(ValueError):
                validate_snapshot(root)

    def test_cost_guard_is_not_a_request_quota(self):
        budget = RepositoryBudget(Recorder(), output_cap=65536, estimated_usd_limit=.01)
        for i in range(25):
            row = budget.admit(request(str(i)))
            row.update(estimated_cost=.0001, stream_done=True)
        self.assertEqual(len(budget.requests),25)
        budget.requests[-1]["estimated_cost"] = .01
        with self.assertRaisesRegex(ValueError,"estimated spend"):
            budget.admit(request("next"))
        self.assertEqual(len(budget.requests),25)

    def test_missing_cost_is_not_assumed_free(self):
        budget = RepositoryBudget(Recorder(), output_cap=65536, estimated_usd_limit=.01)
        budget.admit(request("first"))
        with self.assertRaisesRegex(ValueError,"unknown"):
            budget.admit(request("second"))
        self.assertEqual(len(budget.requests),1)

class RequestBudgetStopTests(unittest.TestCase):
    def test_limit_has_distinct_admission_reason(self):
        budget = RepositoryBudget(Recorder(), output_cap=65536, max_requests=1)
        budget.admit(request("first"))
        with self.assertRaisesRegex(ValueError, "authorized request budget exhausted"):
            budget.admit(request("second"))
        self.assertEqual(len(budget.requests), 1)
        self.assertEqual(budget.stop_reason, "request_budget_exhausted")
