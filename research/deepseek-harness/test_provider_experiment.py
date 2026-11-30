import io
import json
import unittest
from unittest.mock import patch

from provider_experiment import prepare, run


class ProviderExperimentTests(unittest.TestCase):
    def test_factorial_only_varies_scope_and_schema(self):
        variants = [prepare("a", scope, schema) for scope in ("general", "targeted")
                    for schema in ("strict", "simple")]
        self.assertEqual(len({v.source_sha for v in variants}), 1)
        self.assertEqual(len({v.prompt for v in variants}), 4)
        self.assertTrue(all(v.cap == 2048 for v in variants))
        for v in variants:
            self.assertNotIn("AssertionError", v.prompt)

    def test_mock_success_and_incomplete(self):
        class Reply(io.BytesIO):
            status = 200
            def getheader(self, *_):
                return "text/event-stream"

        class Connection:
            done = True
            def __init__(self, *_a, **_kw):
                pass
            def request(self, method, path, body, headers):
                request = json.loads(body)
                assert request["max_tokens"] == 2048
                assert request["reasoning_effort"] == "low"
            def getresponse(self):
                chunk = {"choices": [{"index":0,"delta":{"content":'{"verdict":"BUG","evidence":"Boolean accepted"}'},
                                     "finish_reason":"stop"}],
                         "usage":{"prompt_tokens":10,"completion_tokens":5}}
                return Reply(("data: "+json.dumps(chunk)+"\n\n"+("data: [DONE]\n\n" if self.done else "")).encode())
            def close(self):
                pass

        with patch("provider_experiment.http.client.HTTPSConnection", Connection):
            v = prepare("a", "targeted", "simple")
            row, _ = run(v, authorized=True)
            self.assertEqual(row["status"], "COMPLETED")
            self.assertEqual(row["usage"]["completion_tokens"], 5)
            Connection.done = False
            row, _ = run(v, authorized=True)
            self.assertEqual(row["status"], "INCOMPLETE")
            self.assertEqual(row["outcome"], "incomplete_stream")

    def test_explicit_authorization_and_invalid_route(self):
        v = prepare("a", "general", "strict")
        with patch("provider_experiment.http.client.HTTPSConnection") as connect:
            with self.assertRaises(PermissionError):
                run(v)
            connect.assert_not_called()
        for args in (("x","general","strict"),("a","other","strict"),("a","general","other")):
            with self.assertRaises(ValueError):
                prepare(*args)

    def test_explicit_upstream_error_cannot_be_completed(self):
        from provider_experiment import read_response
        from stream_evidence import StreamEvidence
        class Reply(io.BytesIO):
            status = 200
            def getheader(self, *_):
                return "text/event-stream"
        payload = b'data: {"error":{"message":"SECRET"}}\n\ndata: [DONE]\n\n'
        stream = StreamEvidence({"finish": None})
        with self.assertRaises(ValueError) as caught:
            read_response(Reply(payload), stream)
        self.assertNotIn("SECRET", str(caught.exception))
        self.assertFalse(stream.done)

    def test_context_ab_preserves_task_and_original_line_coordinates(self):
        from provider_experiment import prepare_context, source
        for case in ("a", "b"):
            full = prepare_context(case, "full")
            selected = prepare_context(case, "selected")
            self.assertEqual(full.prompt.split("\n0001 |",1)[0],
                             selected.prompt.split("\n0054 |",1)[0])
            self.assertEqual(full.code, "\n".join(source(case).splitlines()))
            self.assertEqual(selected.code, "\n".join(source(case).splitlines()[53:60]))
            self.assertEqual(full.cap, selected.cap)
            self.assertEqual(full.source_sha, selected.source_sha)
            self.assertNotEqual(full.evidence_sha, selected.evidence_sha)
            self.assertIn("0059 |", full.prompt)
            self.assertIn("0059 |", selected.prompt)

    def test_context_ab_rejects_unexpected_evidence(self):
        from provider_experiment import prepare_context
        with self.assertRaises(ValueError):
            prepare_context("a", "other")
        v = prepare_context("a", "selected")
        from dataclasses import replace
        with patch("provider_experiment.http.client.HTTPSConnection") as connect:
            with self.assertRaises(ValueError):
                run(replace(v, prompt="different"), authorized=True)
            connect.assert_not_called()
