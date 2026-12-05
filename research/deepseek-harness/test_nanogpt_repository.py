"""Existing repository relay: subscription-only provider transfer."""
from contextlib import closing
from types import SimpleNamespace
import http.client
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from repository_relay import RepositoryBudget, RepositoryHandler, repository_server
from repository_review import review_profile
from reviewer_telemetry import Recorder
from smoke import MODEL, serve

USAGE={"active":True,"allowOverage":False,"routing":{
    "billingMode":"subscription_only","subscriptionRequestsPermitted":True,
    "subscriptionQuotaAvailable":True,"paidSpendPolicyAllowsBalance":False,
    "paidOverageEnabled":False}}
MODEL_ID="deepseek/deepseek-v4.1-flash-1017:thinking"

def request():
    return {"model":MODEL,"stream":True,"max_tokens":65536,
            "thinking":{"type":"enabled"},"reasoning_effort":"low",
            "messages":[{"role":"user","content":"inspect fixture"}],
            "tools":[{"type":"function","function":{"name":n}} for n in ("read","grep","glob")]}

class NanoGPTRepositoryTests(unittest.TestCase):
    def test_refuse_non_subscription_route(self):
        for routing in ({"billingMode":"balance_only"},{"paidSpendPolicyAllowsBalance":True},
                        {"paidOverageEnabled":True},{"subscriptionQuotaAvailable":False},
                        {"subscriptionRequestsPermitted":False}):
            usage={**USAGE,"routing":{**USAGE["routing"],**routing}}
            b=RepositoryBudget(Recorder(),output_cap=65536,provider="nanogpt")
            with patch("repository_relay.nano_subscription_usage",return_value=usage):
                with self.assertRaises(ValueError):
                    b.admit(request())
            self.assertEqual(b.requests,[])

    def test_positive_cost_stops_next_turn(self):
        b=RepositoryBudget(Recorder(),output_cap=65536,provider="nanogpt")
        with patch("repository_relay.nano_subscription_usage",return_value=USAGE):
            b.admit(request()).update(cost=.00001,stream_done=True)
            with self.assertRaises(ValueError):
                b.admit(request())
        self.assertEqual(len(b.requests),1)

    def test_existing_relay_translates_model_and_preserves_history(self):
        class Provider:
            errors=[]
            requests=[]
            def next(self,body):
                self.requests.append(body)
                return {"content":"ok"},"stop"
        mock=Provider()
        with tempfile.TemporaryDirectory() as tmp:
            custody=Path(tmp)/"custody";custody.mkdir(mode=0o700)
            repo=Path(tmp)/"repo";repo.mkdir()
            upstream=serve(mock,estimated_cost=0)
            b=RepositoryBudget(Recorder(),output_cap=65536,provider="nanogpt")
            relay=repository_server(b,custody,mock_port=upstream.server_port,repo=repo)
            self.addCleanup(upstream.server_close);self.addCleanup(relay.server_close)
            for server in (upstream,relay):
                t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
                self.addCleanup(t.join,3);self.addCleanup(server.shutdown)
            body=request()
            body["messages"] += [
                {"role":"assistant","content":None,"reasoning":"synthetic retained note",
                 "tool_calls":[{"id":"call_fixture","type":"function",
                                "function":{"name":"read","arguments":'{"file_path":"fixture.txt"}'}}]},
                {"role":"tool","tool_call_id":"call_fixture","content":"fixture status"},
            ]
            expected=json.loads(json.dumps(body["messages"]))
            expected[1]["reasoning_content"]=expected[1].pop("reasoning")
            with patch("repository_relay.nano_subscription_usage",return_value=USAGE):
                with closing(http.client.HTTPConnection("127.0.0.1",relay.server_port,timeout=10)) as c:
                    c.request("POST","/v1/chat/completions",json.dumps(body))
                    with c.getresponse() as r:
                        self.assertEqual(r.status,200)
                        self.assertIn(b"data: [DONE]",r.read())
            self.assertEqual(len(mock.requests),1)
            sent=mock.requests[0]
            self.assertEqual(sent["model"],MODEL_ID)
            self.assertEqual(sent["messages"],expected)
            self.assertIn("reasoning",body["messages"][1])
            self.assertEqual(sent["tools"],body["tools"])
            self.assertEqual(sent["reasoning_effort"],"low")
            self.assertNotIn("thinking",sent)
            self.assertEqual(b.requests[0]["provider"],"nanogpt")
            self.assertEqual(b.requests[0]["model"],MODEL_ID)

    def test_idle_deadline_can_match_long_response_window(self):
        self.assertIn("streamIdleTimeoutMs: 1950000",review_profile(12345,output_cap=65536,stream_idle_ms=1950000))

    def test_unknown_cost_separate_from_authenticated_billing_policy(self):
        b=RepositoryBudget(Recorder(),output_cap=65536,provider="nanogpt")
        with patch("repository_relay.nano_subscription_usage",return_value=USAGE):
            b.admit(request()).update(stream_done=True)
            b.admit(request())
        self.assertEqual(len(b.requests),2)
        self.assertNotIn("cost",b.requests[0])

    def test_existing_canonical_reasoning_is_unchanged(self):
        handler=RepositoryHandler.__new__(RepositoryHandler)
        handler.server=SimpleNamespace(budget=SimpleNamespace(provider="nanogpt"))
        body=request()
        body["messages"].append({"role":"assistant","content":"x","reasoning_content":"note"})
        self.assertEqual(json.loads(handler.provider_payload(json.dumps(body)))["messages"],body["messages"])

    def test_conflicting_reasoning_aliases_are_rejected(self):
        handler=RepositoryHandler.__new__(RepositoryHandler)
        handler.server=SimpleNamespace(budget=SimpleNamespace(provider="nanogpt"))
        body=request()
        body["messages"].append({"role":"assistant","reasoning":"a","reasoning_content":"b"})
        with self.assertRaises(ValueError):
            handler.provider_payload(json.dumps(body))

    def test_identical_reasoning_aliases_are_deduplicated(self):
        handler=RepositoryHandler.__new__(RepositoryHandler)
        handler.server=SimpleNamespace(budget=SimpleNamespace(provider="nanogpt"))
        body=request()
        body["messages"].append({"role":"assistant","reasoning":"note","reasoning_content":"note"})
        self.assertEqual(json.loads(handler.provider_payload(json.dumps(body)))["messages"][-1],
                         {"role":"assistant","reasoning_content":"note"})

    def test_deepinfra_history_is_not_changed(self):
        handler=RepositoryHandler.__new__(RepositoryHandler)
        handler.server=SimpleNamespace(budget=SimpleNamespace(provider="deepinfra"))
        body=request()
        body["messages"].append({"role":"assistant","reasoning":"note"})
        self.assertEqual(json.loads(handler.provider_payload(json.dumps(body)))["messages"],body["messages"])
