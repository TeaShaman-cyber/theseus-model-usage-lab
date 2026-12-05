"""Real loopback HTTP fault injection; never invoke an external model."""
from contextlib import closing, contextmanager
import hashlib
import http.client
import http.server
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from network_deadline import NetworkDeadlines
from repository_relay import RepositoryBudget, repository_server
from reviewer_telemetry import Recorder
from test_nanogpt_repository import USAGE, request


def event(delta, finish=None):
    return ("data: "+json.dumps({"choices":[{"index":0,"delta":delta,
               "finish_reason":finish}]})+"\n\n").encode()


PARTIAL=event({"content":"discarded partial","tool_calls":[{"index":0,"id":"discarded",
    "function":{"name":"read","arguments":'{"file_path":"fixture.py"}'}}]})
GOOD=event({"content":"complete result"})+event({},"stop")+b"data: [DONE]\n\n"


class Provider(http.server.BaseHTTPRequestHandler):
    def log_message(self,*args):pass

    def do_POST(self):
        body=self.rfile.read(int(self.headers["Content-Length"]))
        i=len(self.server.received)
        self.server.received.append(body)
        case=self.server.cases[min(i,len(self.server.cases)-1)]
        self.send_response(403 if case=="forbidden" else 200)
        self.send_header("Content-Type","text/event-stream")
        if case=="broken":
            self.send_header("Transfer-Encoding","chunked")
            self.end_headers()
            self.wfile.write(f"{len(PARTIAL):x}\r\n".encode()+PARTIAL+b"\r\n")
            self.wfile.write(b"100\r\npartial")
            self.wfile.flush()
            return
        self.end_headers()
        if case=="forbidden":return
        if case=="policy":
            self.wfile.write(event({"tool_calls":[{"index":0,"id":"invalid",
                "function":{"name":"write","arguments":"{}"}}]})+event({},"tool_calls")+b"data: [DONE]\n\n")
        elif case=="malformed":
            self.wfile.write(b"data: invalid-json\n\n")
        elif case=="eof":
            self.wfile.write(PARTIAL)
        elif case=="cost":
            self.wfile.write(b'data: {"choices":[],"usage":{"cost":0.01}}\n\n'+PARTIAL)
        else:self.wfile.write(GOOD)


@contextmanager
def fixture(cases, retries, quota=USAGE):
    with tempfile.TemporaryDirectory() as directory:
        base=Path(directory);repo=base/"repo";repo.mkdir()
        custody=base/"custody";custody.mkdir(mode=0o700)
        (repo/"fixture.py").write_text("pass\n")
        with http.server.HTTPServer(("127.0.0.1",0),Provider) as upstream:
            upstream.cases=cases;upstream.received=[]
            recorder=Recorder()
            budget=RepositoryBudget(recorder,output_cap=65536,provider="nanogpt")
            relay=repository_server(budget,custody,mock_port=upstream.server_port,repo=repo,
                deadlines=NetworkDeadlines(5,5,6),transport_retries=retries)
            servers=[upstream,relay]
            threads=[threading.Thread(target=s.serve_forever,kwargs={"poll_interval":.01},daemon=True) for s in servers]
            for t in threads:t.start()
            def post():
                with closing(http.client.HTTPConnection("127.0.0.1",relay.server_port,timeout=10)) as c:
                    c.request("POST","/v1/chat/completions",json.dumps(request()))
                    with c.getresponse() as r:return r.status,r.read()
            try:
                with patch("repository_relay.nano_subscription_usage",side_effect=lambda:quota() if callable(quota) else quota) as admission, patch("repository_transport_retry.retry_wait",return_value=None):
                    yield post,upstream,budget,recorder,custody,admission
            finally:
                for s,t in zip(servers,threads):s.shutdown();s.server_close();t.join(3)


class RepositoryTransportRetryTests(unittest.TestCase):
    def test_partial_stream_recovered_without_partial_delivery_or_new_logical_turn(self):
        with fixture(["broken","good"],3) as (post,up,budget,rec,custody,admission):
            status,body=post()
            self.assertEqual(status,200)
            self.assertIn(GOOD.rstrip(b'\n')+b'\n',body)
            self.assertNotIn(b"discarded",body)
            self.assertEqual(up.received,[up.received[0]]*2)
            self.assertEqual(admission.call_count,2)
            self.assertFalse(budget.failed)
            self.assertEqual(len(rec.calls),1)
            self.assertEqual(rec.calls[0]["proposed"],[])
            turn,=custody.iterdir()
            attempts=sorted((turn/"attempts").iterdir())
            self.assertEqual(len(attempts),2)
            for a in attempts:
                raw=(a/"provider-response.sse").read_bytes()
                terminal=json.loads((a/"wire-terminal.json").read_bytes())
                self.assertEqual(hashlib.sha256(raw).hexdigest(),terminal["response_sha256"])
                self.assertEqual((a/"provider-request.json").read_bytes(),up.received[0])
            self.assertFalse(json.loads((attempts[0]/"wire-terminal.json").read_bytes())["stream_done"])
            self.assertEqual((turn/"provider-response.sse").read_bytes(),GOOD.rstrip(b"\n")+b"\n")
            self.assertEqual(rec.calls[0]["transport_attempts"],2)
            self.assertEqual(rec.calls[0]["transport_retries"],1)
            self.assertEqual(rec.calls[0]["failed_attempts"][0]["transport_error_class"],"IncompleteRead")
            self.assertGreaterEqual(post()[0],400)
            self.assertEqual(len(up.received),2)

    def test_exhaustion_is_bounded(self):
        with fixture(["broken"],3) as (post,up,budget,rec,custody,admission):
            _,body=post()
            self.assertNotIn(b"[DONE]",body)
            self.assertNotIn(b"discarded",body)
            self.assertEqual(len(up.received),4)
            self.assertTrue(budget.failed)
            self.assertEqual(len(rec.calls),1)
            self.assertEqual(rec.calls[0]["transport_attempts"],4)
            self.assertEqual(rec.calls[0]["proposed"],[])

    def test_policy_and_protocol_rejection_not_retried(self):
        for case in ("forbidden","policy","malformed"):
            with self.subTest(case=case),fixture([case,"good"],3) as (post,up,budget,rec,custody,admission):
                _,body=post()
                self.assertNotIn(b"[DONE]",body)
                self.assertEqual(len(up.received),1)
                self.assertTrue(budget.failed)

    def test_subscription_rechecked_and_rejected_before_retry(self):
        quotas=iter([USAGE,{**USAGE,"allowOverage":True}])
        with fixture(["broken","good"],3,lambda:next(quotas)) as (post,up,budget,rec,custody,admission):
            _,body=post()
            self.assertNotIn(b"[DONE]",body)
            self.assertEqual(len(up.received),1)
            self.assertEqual(admission.call_count,2)
            self.assertTrue(budget.failed)

    def test_strict_default_retains_no_retry(self):
        with fixture(["broken","good"],0) as (post,up,budget,rec,custody,admission):
            _,body=post()
            self.assertNotIn(b"[DONE]",body)
            self.assertEqual(len(up.received),1)
            self.assertTrue(budget.failed)

    def test_eof_and_cost_boundary(self):
        with fixture(["eof","good"],3) as (post,up,budget,rec,custody,admission):
            _,body=post()
            self.assertIn(b"[DONE]",body)
            self.assertEqual(len(up.received),2)
            self.assertEqual(rec.calls[0]["failed_attempts"][0]["transport_error_class"],"IncompleteProviderStream")
        with fixture(["cost","good"],3) as (post,up,budget,rec,custody,admission):
            _,body=post()
            self.assertNotIn(b"[DONE]",body)
            self.assertEqual(len(up.received),1)
            self.assertTrue(budget.failed)
