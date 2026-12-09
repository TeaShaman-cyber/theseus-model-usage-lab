"""Freehand has its own admission profile; shared transport and journal are real."""
import hashlib
import http.client
import json
from pathlib import Path
import tempfile
import threading
import unittest
from contextlib import ExitStack, closing
from unittest.mock import patch

from freehand_relay import FreehandBudget, freehand_server, GLM_MODEL
from reviewer_telemetry import Recorder
from network_deadline import NetworkDeadlines
from smoke import serve


def body():
    return {"model":GLM_MODEL,"stream":True,"stream_options":{"include_usage":True},
            "max_tokens":4096,"reasoning_effort":"high",
            "messages":[{"role":"system","content":"synthetic"},{"role":"user","content":"fixture"}],
            "tools":[{"type":"function","function":{"name":"bash","parameters":{"type":"object"}}}]}


class Provider:
    def __init__(self):
        self.requests=[];self.errors=[]
    def next(self,b):
        self.requests.append(b)
        return {"content":"synthetic final"},"stop"


class FreehandRelayTests(unittest.TestCase):
    def test_exact_native_and_wire_custody_and_request_cap(self):
        with tempfile.TemporaryDirectory() as td, ExitStack() as stack:
            p=Path(td);provider=Provider();upstream=serve(provider)
            recorder=Recorder()
            budget=FreehandBudget(recorder,output_cap=4096,max_requests=1,mock=True)
            server=freehand_server(budget,p,mock_port=upstream.server_port,
                                   deadlines=NetworkDeadlines(5,5,10))
            for srv in (upstream,server):
                t=threading.Thread(target=srv.serve_forever,daemon=True);t.start()
                stack.callback(srv.server_close);stack.callback(t.join,3);stack.callback(srv.shutdown)
            b=body();raw=json.dumps(b,ensure_ascii=False).encode()
            def post(value):
                with closing(http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=10)) as c:
                    c.request("POST","/v1/chat/completions",body=value)
                    with c.getresponse() as r:return r.status,r.read()
            self.assertIn(b"data: [DONE]",post(raw)[1])
            t,=p.iterdir()
            self.assertEqual((t/"native-request.json").read_bytes(),raw)
            self.assertEqual((t/"provider-request.json").read_bytes(),raw)
            self.assertEqual(json.loads((t/"dispatch-reservation.json").read_bytes())["wire_sha256"],hashlib.sha256(raw).hexdigest())
            self.assertTrue(json.loads((t/"wire-terminal.json").read_bytes())["stream_done"])
            self.assertEqual(json.loads((t/"provider-final.json").read_bytes())["final_content"],"synthetic final")
            b["messages"].append({"role":"user","content":"new"})
            self.assertGreaterEqual(post(json.dumps(b).encode())[0],400)
            self.assertEqual(budget.stop_reason,"request_budget_exhausted")
            self.assertEqual(len(provider.requests),1)
            self.assertEqual(len(recorder.context_events),1)

    def test_reject_different_tool_model_or_extra_route(self):
        for delta in ({"model":"other"},{"tools":[]},{"tools":[{"function":{"name":"read"}}]},
                      {"max_tokens":4097},{"reasoning_effort":"low"},{"stream":False},
                      {"provider":{"allow_fallbacks":True}},{"n":2},{"thinking":{"type":"enabled"}}):
            with self.subTest(delta=delta):
                budget=FreehandBudget(Recorder(),output_cap=4096,max_requests=1,mock=True)
                with self.assertRaises(ValueError):budget.admit(body()|delta)
                self.assertEqual(budget.requests,[])

    def test_live_requires_subscription_and_prior_complete(self):
        b=FreehandBudget(Recorder(),output_cap=4096,max_requests=2)
        with patch("repository_relay.nano_subscription_usage",return_value={}):
            with self.assertRaises(ValueError):b.admit(body())
        self.assertEqual(b.requests,[])
        good={"active":True,"allowOverage":False,"routing":{"billingMode":"subscription_only",
              "subscriptionRequestsPermitted":True,"subscriptionQuotaAvailable":True,
              "paidSpendPolicyAllowsBalance":False,"paidOverageEnabled":False}}
        with patch("repository_relay.nano_subscription_usage",return_value=good):
            b.admit(body())
            with self.assertRaises(ValueError):b.admit(body())
        self.assertEqual(len(b.requests),1)
        self.assertEqual(b.stop_reason,"subscription_incomplete_or_nonzero_cost")

    def test_mock_route_cannot_be_used_as_live(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError):
                freehand_server(FreehandBudget(Recorder(),output_cap=4096,max_requests=1,mock=True),
                                Path(td),mock_port=None,deadlines=NetworkDeadlines(5,5,10))
