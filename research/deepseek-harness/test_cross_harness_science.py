import json
import http.client
import http.server
import tempfile
import threading
import unittest
from contextlib import ExitStack, closing
from pathlib import Path
from reviewer_telemetry import Recorder
from repository_relay import RepositoryBudget, repository_server
from test_repository_relay import request
from freehand_relay import FreehandBudget, freehand_server
from test_freehand_relay import body as freehand_body
from network_deadline import NetworkDeadlines

def wire(choices, usage=None, done=True):
    events = [{"choices": choices}]
    if usage is not None:
        events.append({"choices": [], "usage": usage})
    return b"".join(b"data: "+json.dumps(e).encode()+b"\n\n" for e in events)+(b"data: [DONE]\n\n" if done else b"")

def probe(raw, *, profile="dsh", request_extra=None):
    seen=[]
    class Provider(http.server.BaseHTTPRequestHandler):
        def log_message(self,*a): pass
        def do_POST(self):
            seen.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            self.send_response(200)
            self.send_header("Content-Type","text/event-stream")
            self.end_headers()
            self.wfile.write(raw)
    with tempfile.TemporaryDirectory() as td, ExitStack() as stack:
        root=Path(td)
        repo=root/"repo";repo.mkdir();(repo/"fixture.txt").write_text("fixture")
        custody=root/"custody";custody.mkdir(mode=0o700)
        upstream=http.server.HTTPServer(("127.0.0.1",0),Provider)
        rec=Recorder()
        if profile=="dsh":
            budget=RepositoryBudget(rec,output_cap=65536,max_requests=1)
            relay=repository_server(budget,custody,mock_port=upstream.server_port,repo=repo)
            b=request("fixture")
        else:
            budget=FreehandBudget(rec,output_cap=4096,max_requests=1,mock=True)
            relay=freehand_server(budget,custody,mock_port=upstream.server_port,deadlines=NetworkDeadlines(5,5,10))
            b=freehand_body()
        b.update(request_extra or {})
        for srv in (upstream,relay):
            t=threading.Thread(target=srv.serve_forever,daemon=True);t.start()
            stack.callback(srv.server_close);stack.callback(t.join,3);stack.callback(srv.shutdown)
        with closing(http.client.HTTPConnection("127.0.0.1",relay.server_port,timeout=10)) as c:
            c.request("POST","/v1/chat/completions",body=json.dumps(b).encode())
            with c.getresponse() as r:
                response=r.read()
                status=r.status
        relay.shutdown()
        row=rec.calls[0] if rec.calls else {}
        result={"http":status,"provider_requests":len(seen),"n":seen[0].get("n") if seen else None,
                "done_delivered":b"data: [DONE]" in response,"stream_done":row.get("stream_done"),
                "outcome":row.get("outcome"),"capture_status":row.get("capture_status"),
                "delivery":row.get("downstream_delivery"),"usage":row.get("usage"),
                "output_chars":row.get("output_chars"),"final_exists":bool(list(custody.glob("*/provider-final.json")))}
        return result

class CrossHarnessTests(unittest.TestCase):
    def test_normal(self):
        for profile in ("dsh","freehand"):
            r=probe(wire([{"index":0,"delta":{"content":"A"},"finish_reason":"stop"}],{"prompt_tokens":12,"completion_tokens":2}),profile=profile)
            print(profile,"normal",r)
            self.assertTrue(r["done_delivered"] and r["final_exists"])
    def test_missing_usage(self):
        for profile in ("dsh","freehand"):
            r=probe(wire([{"index":0,"delta":{"content":"A"},"finish_reason":"stop"}]),profile=profile)
            print(profile,"missing usage",r)
            self.assertIsNone(r["usage"])
            self.assertTrue(r["done_delivered"])
    def test_incomplete_stream(self):
        for profile in ("dsh","freehand"):
            r=probe(wire([{"index":0,"delta":{"content":"A"},"finish_reason":"stop"}],done=False),profile=profile)
            print(profile,"incomplete",r)
            self.assertFalse(r["done_delivered"] or r["final_exists"])
    def test_multiple_choices(self):
        for profile in ("dsh","freehand"):
            with self.subTest(profile=profile):
                r=probe(wire([{"index":0,"delta":{"content":"A"},"finish_reason":"stop"},{"index":1,"delta":{"content":"B"},"finish_reason":"stop"}]),profile=profile)
                print(profile,"multiple choices",r)
                self.assertFalse(r["done_delivered"])
    def test_n_two_rejected(self):
        for profile in ("dsh","freehand"):
            with self.subTest(profile=profile):
                r=probe(wire([{"index":0,"delta":{"content":"A"},"finish_reason":"stop"}]),profile=profile,request_extra={"n":2})
                print(profile,"n=2",r)
                self.assertEqual(r["provider_requests"],0)

    def test_choice_one_arriving_in_own_chunk_is_rejected(self):
        for profile in ("dsh", "freehand"):
            with self.subTest(profile=profile):
                first=wire([{"index":0,"delta":{"content":"A"}}],done=False)
                second=wire([{"index":1,"delta":{"content":"B"},"finish_reason":"stop"}])
                r=probe(first+second,profile=profile)
                self.assertFalse(r["done_delivered"] or r["final_exists"])

    def test_repeated_item_removal_is_visible_in_projection(self):
        rec=Recorder()
        item={"role":"user","content":"repeated"}
        rec.context_projection({"request_index":1},[item,item],128)
        rec.context_projection({"request_index":2},[item],64)
        attrs=rec.context_events[-1]["attributes"]
        self.assertEqual(attrs["reviewer.context.common_prefix_message_count"],1)
        self.assertEqual(attrs["reviewer.context.removed_suffix_message_count"],1)
        self.assertEqual(attrs["reviewer.context.changed_suffix_message_count"],0)
        self.assertEqual(attrs["reviewer.context.projection_delta"],"suffix_removed")

    def test_restarted_relay_preserves_distinct_custody(self):
        from smoke import serve
        from test_repository_relay import Provider
        with tempfile.TemporaryDirectory() as td, ExitStack() as stack:
            root=Path(td)
            provider=Provider()
            upstream=serve(provider)
            t=threading.Thread(target=upstream.serve_forever,daemon=True);t.start()
            stack.callback(upstream.server_close);stack.callback(t.join,3);stack.callback(upstream.shutdown)
            def phase(messages):
                rec=Recorder()
                budget=RepositoryBudget(rec,output_cap=65536,max_requests=3)
                relay=repository_server(budget,root,mock_port=upstream.server_port)
                t=threading.Thread(target=relay.serve_forever,daemon=True);t.start()
                statuses=[]
                try:
                    for m in messages:
                        with closing(http.client.HTTPConnection("127.0.0.1",relay.server_port,timeout=10)) as c:
                            c.request("POST","/v1/chat/completions",body=json.dumps(request(m)).encode())
                            with c.getresponse() as r:
                                statuses.append((r.status,b"[DONE]" in r.read()))
                finally:
                    relay.shutdown();relay.server_close();t.join(3)
                return statuses,rec
            first,rec1=phase(["first"])
            prior,=root.iterdir()
            archived=(prior/"provider-request.json").read_bytes()
            second,rec2=phase(["first","second"])
            self.assertEqual(first,[(200,True)])
            self.assertFalse(second[0][1])
            # Rejected duplicate deliberately fails the budget; a fresh relay
            # is required for a separate, explicitly new experimental phase.
            self.assertFalse(second[1][1])
            third,rec3=phase(["second"])
            self.assertEqual(third,[(200,True)])
            self.assertEqual(len(provider.requests),2)
            self.assertEqual(len(list(root.iterdir())),2)
            self.assertEqual((prior/"provider-request.json").read_bytes(),archived)
            self.assertEqual(rec1.calls[0]["request_index"],1)
            self.assertEqual(rec3.calls[0]["request_index"],1)
            self.assertNotEqual(rec1.calls[0]["logical_id"],rec3.calls[0]["logical_id"])
