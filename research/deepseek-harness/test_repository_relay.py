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
