import json
import subprocess
from pathlib import Path
import unittest
from reviewer_telemetry import project, evaluate

class TelemetryTests(unittest.TestCase):
    def fixture(self):
        events = [(11, {"type":"session","sessionId":"s"}),
                  (30, {"type":"tool_call","callId":"c1","tool":"read","input":{"secret":"NEVER_EXPORT"}}),
                  (40, {"type":"tool_result","callId":"c1","status":"completed","result":"NEVER_EXPORT"}),
                  (90, {"type":"final","sessionId":"s","reason":{"kind":"completed"},"text":"NEVER_EXPORT"})]
        calls = [{"start":15,"end":25,"model":"deepseek-v4.1-flash-1017","finish":"tool_calls","proposed":[("c1","read")],"usage":{"prompt_tokens":10,"completion_tokens":5}},
                 {"start":50,"end":60,"model":"deepseek-v4.1-flash-1017","finish":"stop","proposed":[],"usage":{"prompt_tokens":10,"completion_tokens":5}}]
        return events,calls

    def test_actual_lifecycle_and_privacy(self):
        events,calls=self.fixture()
        payload, facts=project(events,calls,10,100,0,True,"a"*40)
        spans=payload["resourceSpans"][0]["scopeSpans"][0]["spans"]
        self.assertEqual(len(spans),4)
        self.assertEqual(len({s["traceId"] for s in spans}),1)
        self.assertTrue(all(s["parentSpanId"]==spans[0]["spanId"] for s in spans[1:]))
        self.assertNotIn("NEVER_EXPORT",json.dumps(payload))
        self.assertEqual(evaluate(facts),{"completion_integrity":1,"tool_call_integrity":1})
        self.assertEqual(facts["tool_results"],1)

    def test_missing_duplicate_or_mismatched_results_not_clean(self):
        events,calls=self.fixture()
        for bad in (events[:2]+events[3:],events[:3]+[events[2]]+events[3:],events[:2]+[(40,dict(events[2][1],callId="c2"))]+events[3:]):
            _,facts=project(bad,calls,10,100,0,True,"a"*40)
            self.assertEqual(evaluate(facts)["tool_call_integrity"],0)
        _,facts=project(events[:-1],calls,10,100,0,False,"a"*40)
        self.assertEqual(evaluate(facts)["completion_integrity"],0)

    def test_result_before_call_does_not_correlate(self):
        events,calls=self.fixture()
        events[1],events[2]=events[2],events[1]
        _,facts=project(events,calls,10,100,0,True,"a"*40)
        self.assertEqual(evaluate(facts)["tool_call_integrity"],0)

    def test_denial_is_not_success(self):
        events,calls=self.fixture()
        events[2]=(40,dict(events[2][1],status="error"))
        _,facts=project(events,calls,10,100,0,True,"a"*40)
        self.assertEqual(facts["tool_errors"],1)
        self.assertEqual(evaluate(facts)["tool_call_integrity"],1)

    def test_langfuse_evaluator_negative_controls(self):
        source=Path(__file__).with_name("langfuse-reviewer-evaluator.js")
        script = r"""
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const f=vm.runInNewContext(fs.readFileSync(process.argv[1],'utf8')+'\nevaluate');
const good={completed:true,correlated:true,model_calls:6,tool_requested:5,tool_observed:5,tool_results:5,tool_errors:1};
const score=o=>f({observation:{output:o}}).scores.map(x=>x.value).join(',');
assert.equal(score(JSON.stringify(good)),'true,true');
assert.equal(score({...good,tool_results:4}),'true,false');
assert.equal(score({...good,completed:false}),'false,true');
assert.equal(score('invalid'),'false,false');
assert.equal(score({...good,model_calls:0}),'false,true');
"""
        subprocess.run(["node","-e",script,str(source)],check=True)

    def test_langfuse_resource_url_rejects_traversal(self):
        from setup_langfuse import resource_url
        identifier="cmx3lapoj008rad0eevrlqw7r"
        self.assertTrue(resource_url("evaluators", identifier).endswith("/evaluators/"+identifier))
        for bad in ("../projects", "a/b", "https://other.invalid", "%2e%2e", "", None):
            with self.assertRaises(ValueError):
                resource_url("evaluators", bad)
        with self.assertRaises(ValueError):
            resource_url("projects", identifier)

    def test_direct_provider_identity_not_hardcoded_to_bothub(self):
        _, calls = self.fixture()
        call = dict(calls[-1], provider="deepinfra", model="deepseek-ai/DeepSeek-V4.1-Flash-1017")
        payload, facts = project([], [call], 1, 100, None, True, "a"*40, mode="direct", mock=False)
        span = payload["resourceSpans"][0]["scopeSpans"][0]["spans"][1]
        attrs = {a["key"]:a["value"].get("stringValue") for a in span["attributes"]}
        self.assertEqual(attrs["gen_ai.provider.name"], "deepinfra")
        self.assertEqual(attrs["gen_ai.request.model"], call["model"])

    def test_nanogpt_profiles_preserve_observed_model_ids(self):
        _, calls = self.fixture()
        for model in ("z-ai/glm-5.4:thinking", "xiaomi/mimo-v2.6-pro",
                      "moonshotai/kimi-k2.7-code"):
            call = dict(calls[-1], provider="nanogpt", model=model)
            payload, _ = project([], [call], 1, 100, None, True, "a"*40,
                                  mode="direct", mock=False)
            span = payload["resourceSpans"][0]["scopeSpans"][0]["spans"][1]
            attrs = {a["key"]:a["value"].get("stringValue") for a in span["attributes"]}
            self.assertEqual(attrs["gen_ai.provider.name"], "nanogpt")
            self.assertEqual(attrs["gen_ai.request.model"], model)

    def test_unrecognized_model_id_remains_redacted(self):
        _, calls = self.fixture()
        call = dict(calls[-1], provider="nanogpt", model="private/custom-route")
        payload, _ = project([], [call], 1, 100, None, True, "a"*40,
                              mode="direct", mock=False)
        span = payload["resourceSpans"][0]["scopeSpans"][0]["spans"][1]
        attrs = {a["key"]:a["value"].get("stringValue") for a in span["attributes"]}
        self.assertEqual(attrs["gen_ai.request.model"], "unknown")

    def test_workspace_tool_attribution_preserves_only_known_names(self):
        events,calls=self.fixture()
        for name,expected in (("mcp__evidence__impact","mcp__evidence__impact"),
                              ("mcp__evidence__search","mcp__evidence__search"),
                              ("mcp__untrusted__private","unknown")):
            events[1]=(30,dict(events[1][1],tool=name))
            calls[0]=dict(calls[0],proposed=[("c1",name)])
            payload,_=project(events,calls,10,100,0,True,"a"*40)
            spans=payload["resourceSpans"][0]["scopeSpans"][0]["spans"]
            self.assertIn("tool."+expected,{s["name"] for s in spans})

    def test_journal_status_export_without_response_content(self):
        _, calls = self.fixture()
        call = dict(calls[-1], capture_status="SAVED", downstream_delivery="FAILED",
                    final_content="PRIVATE_RESPONSE", capture_sha256="PRIVATE_HASH")
        payload, _ = project([], [call], 1, 100, None, False, "a"*40, mode="direct")
        serialized = json.dumps(payload)
        self.assertIn("reviewer.capture_status", serialized)
        self.assertIn("reviewer.downstream_delivery", serialized)
        self.assertNotIn("PRIVATE_RESPONSE", serialized)
        self.assertNotIn("PRIVATE_HASH", serialized)

    def test_transport_attempts_do_not_duplicate_logical_tools_or_usage(self):
        events,calls=self.fixture()
        calls[0].update(transport_attempts=2,transport_retries=1,downstream_delivery="WRITTEN",
            failed_attempts=[{"start":15,"end":18,"outcome":"transport_error",
                              "transport_error_class":"IncompleteRead",
                              "proposed":[("NEVER_EXPORT","read")],
                              "usage":None,"downstream_delivery":"NOT_STARTED"}])
        payload,facts=project(events,calls,10,100,0,True,"a"*40)
        self.assertEqual(facts["model_calls"],2)
        self.assertEqual(facts["physical_attempts"],3)
        self.assertEqual(facts["transport_retries"],1)
        self.assertEqual(facts["retry_recovered_turns"],1)
        self.assertEqual(facts["attempt_failures"],1)
        self.assertEqual(facts["attempt_usage_unknown"],1)
        self.assertTrue(facts["correlated"])
        self.assertTrue(facts["completed"])
        spans=payload["resourceSpans"][0]["scopeSpans"][0]["spans"]
        self.assertEqual(sum(s["name"]=="reviewer.transport_attempt" for s in spans),1)
        self.assertNotIn("NEVER_EXPORT",json.dumps(payload))
