import io
import json
import unittest
import subprocess
import sys
from http.client import HTTPException
from unittest.mock import patch

from live import Budget, make_server
from historical import plain
from reviewer_telemetry import Recorder, project
from stream_evidence import StreamEvidence

def event(delta=None, finish=None, usage=None):
    e = {"choices": [{"index":0,"delta":delta or {},"finish_reason":finish}]}
    if usage is not None:
        e["usage"] = usage
    return e

def wire(e):
    return ("data: " + json.dumps(e) + "\n\n").encode()

class StreamTests(unittest.TestCase):
    def test_fragmented_calls_and_length_without_final(self):
        row = {"max_tokens": 2048, "finish": None, "usage": None}
        s = StreamEvidence(row)
        s.observe(event({"tool_calls":[{"index":0,"id":"call_","function":{"name":"re","arguments":"SECRET"}}]}))
        s.observe(event({"tool_calls":[{"index":0,"id":"1","function":{"name":"ad","arguments":"SECRET"}}],
                         "reasoning_content":"SECRET"}))
        s.observe(event(finish="length",usage={"completion_tokens":2048,
                     "completion_tokens_details":{"reasoning_tokens":2048}}))
        s.done = True
        c = s.finish(10,20)
        self.assertEqual(c["proposed"], [("call_1","read")])
        self.assertEqual(c["outcome"],"budget_exhausted")
        self.assertEqual(c["reasoning_tokens"],2048)
        self.assertNotIn("SECRET",json.dumps([c,row]))

    def test_missing_done_and_missing_usage_are_distinct(self):
        for done, expected in ((False,"incomplete_stream"),(True,"stop")):
            s=StreamEvidence({"max_tokens":2048,"finish":None,"usage":None})
            s.observe(event({"content":"SECRET"},finish="stop"))
            s.done=done
            c=s.finish(1,2)
            self.assertEqual(c["outcome"],expected)
            self.assertIsNone(c["usage"])
            self.assertEqual(c["output_chars"],6)

    def test_transport_timeout_is_not_clean(self):
        s=StreamEvidence({"max_tokens":2048,"finish":None,"usage":None,
                          "transport_error":True,"transport_error_class":"TimeoutError"})
        s.observe(event({"reasoning_content":"SECRET"}))
        self.assertEqual(s.finish(1,2)["outcome"],"timeout")

    def test_actual_relay_rejects_missing_done_and_records_usage(self):
        import threading
        class Reply(io.BytesIO):
            status=200
            def getheader(self,*a): return "text/event-stream"
        class Connection:
            def __init__(self,*a,**kw): pass
            def request(self,*a,**kw): pass
            def getresponse(self):
                return Reply(wire(event({"content":"{}"},finish="stop",
                               usage={"prompt_tokens":2,"completion_tokens":1})))
            def close(self): pass
        recorder=Recorder()
        b=Budget(plain=True,allowed_paths={},reasoning="off",observer=recorder)
        with patch("live.http.client.HTTPSConnection", Connection):
            server=make_server("fixture-key",b)
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                with self.assertRaises((ValueError,HTTPException)):
                    plain(server.server_port,"","",prompt="fixture")
            finally:
                server.shutdown()
                server.server_close()
                thread.join(3)
        self.assertFalse(b.requests[0]["stream_done"])
        self.assertEqual(recorder.calls[0]["outcome"],"incomplete_stream")

    def test_projection_exposes_failures_without_raw_payload(self):
        s=StreamEvidence({"max_tokens":2048,"finish":None,"usage":None})
        s.observe(event({"reasoning_content":"SECRET"},finish="length",
                        usage={"completion_tokens":2048,"completion_tokens_details":{"reasoning_tokens":2048}}))
        s.done=True
        payload,facts=project([], [s.finish(2,3)],1,4,None,False,"a"*40, mode="bounded",mock=True)
        self.assertFalse(facts["completed"])
        self.assertEqual(facts["budget_exhausted"],1)
        self.assertNotIn("SECRET",json.dumps(payload))

    def test_subprocess_timeout_is_distinct_from_provider_timeout(self):
        recorder = Recorder()
        with self.assertRaises(subprocess.TimeoutExpired):
            recorder.run([sys.executable, "-c", "import time; time.sleep(2)"],
                         cwd=".", env={}, timeout=0.1)
        self.assertTrue(recorder.process_timeout)
        _, facts = project(recorder.events, recorder.calls, 1, 2, recorder.exit_code,
                           False, "a"*40, mode="bounded", process_timeout=True)
        self.assertTrue(facts["process_timeout"])
        self.assertEqual(facts["timeouts"], 0)
        self.assertFalse(facts["completed"])

    def test_no_export_unless_explicit_opt_in(self):
        from reviewer_telemetry import optional_recorder, finish_attempt
        with patch.dict("os.environ", {}, clear=True), patch("reviewer_telemetry.export") as send:
            self.assertIsNone(optional_recorder())
            self.assertIsNone(finish_attempt(None, {}, mode="bounded"))
            send.assert_not_called()

    def test_context_projection_receipt_survives_export_failure(self):
        from reviewer_telemetry import finish_attempt
        recorder = Recorder()
        recorder.context_projection(
            {"request_index": 1, "provider": "nanogpt",
             "model": "z-ai/glm-5.4:thinking", "max_tokens": 1024, "tools": []},
            [{"role": "user", "content": "PRIVATE_REQUEST"}], 256)
        with patch("reviewer_telemetry.export", side_effect=OSError("PRIVATE_ERROR")):
            result = finish_attempt(recorder, {"status": "INCOMPLETE"}, mode="direct")
        self.assertEqual(result["export_error"], "OSError")
        self.assertEqual(len(result.get("context_projections", [])), 1)
        self.assertNotIn("PRIVATE_", json.dumps(result))

    def test_export_failure_is_advisory(self):
        from reviewer_telemetry import finish_attempt
        with patch("reviewer_telemetry.export", side_effect=OSError("sensitive")):
            result = finish_attempt(Recorder(), {"status": "INCOMPLETE"}, mode="bounded")
        self.assertEqual(result, {"export_error": "OSError", "context_projections": []})

    def test_nullable_tool_calls_are_not_proposals(self):
        s=StreamEvidence({"finish":None})
        s.observe(event({"role":"assistant","content":None,"tool_calls":None}))
        s.observe(event({"content":"answer","tool_calls":None},finish="stop",usage={
            "prompt_tokens":12,"completion_tokens":3,"estimated_cost":0.000002,
            "prompt_tokens_details":{"cached_tokens":2}}))
        s.done=True
        result=s.finish(1,2)
        self.assertEqual(result["proposed"],[])
        self.assertEqual(result["outcome"],"stop")
        self.assertEqual(result.get("cached_tokens"),2)
        self.assertEqual(result["estimated_cost"],0.000002)
        self.assertEqual(result["nullable_tool_calls"],2)

    def test_cache_read_and_creation_usage_are_preserved(self):
        usage = {
            "prompt_tokens": 100,
            "completion_tokens": 20,
            "cache_read_input_tokens": 80,
            "cache_creation_input_tokens": 10,
            "prompt_tokens_details": {
                "cached_tokens": 75,
                "created_cache_tokens": 5,
            },
        }
        evidence = StreamEvidence({"max_tokens": 2048})
        evidence.observe(event(finish="stop", usage=usage))
        evidence.done = True
        result = evidence.finish(1, 2)
        self.assertEqual(result.get("cache_read_input_tokens"), 80)
        self.assertEqual(result.get("cache_creation_input_tokens"), 10)
        self.assertEqual(result.get("cached_tokens"), 75)
        self.assertEqual(result.get("created_cache_tokens"), 5)

    def test_non_array_tool_calls_are_invalid(self):
        s=StreamEvidence({})
        with self.assertRaises(ValueError):
            s.observe(event({"tool_calls":{"index":0}}))

    def test_stream_limit_is_bound_at_reader_start(self):
        import stream_evidence as se
        raw = wire(event({'content':'fixture'})) + b'data: [DONE]\n'
        class ChangingLimit(io.BytesIO):
            def readline(self, limit):
                se.MAX_STREAM = 1
                return super().readline(limit)
        with patch.object(se, 'MAX_STREAM', len(raw)):
            evidence = StreamEvidence({})
            self.assertEqual(b''.join(line for line,_ in se.read_sse(ChangingLimit(raw),evidence)), raw)
            self.assertTrue(evidence.done)
