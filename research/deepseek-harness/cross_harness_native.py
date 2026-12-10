"""Keyless comparison of pinned native DSH vs the experimental relay.

Only synthetic SSE, temporary native home, read-only tools, no live provider.
"""
from contextlib import ExitStack
import http.server
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading

from repository_relay import RepositoryBudget, repository_server
from repository_review import review_profile
from reviewer_telemetry import Recorder, native_completed

MODEL = "deepseek-v4.1-flash-1017"


def response(case):
    common = {"id":"chatcmpl-fixture","object":"chat.completion.chunk","created":1,"model":MODEL}
    events = [dict(common, choices=[{"index":0,"delta":{"role":"assistant","content":"A"},
                                   "finish_reason":None}])]
    if case == "multiple":
        events.append(dict(common, choices=[{"index":1,"delta":{"content":"B"},"finish_reason":"stop"}]))
    else:
        events.append(dict(common, choices=[{"index":0,"delta":{},"finish_reason":"stop"}]))
    if case in ("normal","multiple"):
        events.append(dict(common, choices=[], usage={"prompt_tokens":12,"completion_tokens":2,"total_tokens":14}))
    raw = b"".join(b"data: "+json.dumps(e).encode()+b"\n\n" for e in events)
    return raw + (b"data: [DONE]\n\n" if case != "incomplete" else b"")


def run(binary, case, guarded):
    seen=[]
    raw=response(case)
    class Provider(http.server.BaseHTTPRequestHandler):
        def log_message(self,*a): pass
        def do_POST(self):
            if self.path != "/v1/chat/completions" or len(seen)>=3:
                self.send_error(400)
                return
            seen.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            self.send_response(200)
            self.send_header("Content-Type","text/event-stream")
            self.end_headers()
            self.wfile.write(raw)

    with tempfile.TemporaryDirectory(prefix="dsh-cross-harness-") as directory, ExitStack() as stack:
        root=Path(directory);root.chmod(0o755)
        repo=root/"repo";repo.mkdir();(repo/"fixture.txt").write_text("synthetic\n")
        home=root/"home";home.mkdir(mode=0o700)
        subprocess.run(["sudo","-n","chown","nobody",str(home)],check=True)
        stack.callback(subprocess.run,["sudo","-n","rm","-rf","--",str(home)],check=True)
        custody=root/"custody";custody.mkdir(mode=0o700)
        upstream=http.server.HTTPServer(("127.0.0.1",0),Provider)
        rec=Recorder()
        budget=RepositoryBudget(rec,output_cap=65536,max_requests=1)
        relay=repository_server(budget,custody,mock_port=upstream.server_port,repo=repo) if guarded else None
        for srv in ([upstream,relay] if guarded else [upstream]):
            t=threading.Thread(target=srv.serve_forever,kwargs={"poll_interval":.01},daemon=True);t.start()
            stack.callback(srv.server_close);stack.callback(t.join,3);stack.callback(srv.shutdown)
        patch=root/"review.patch.yml"
        patch.write_text(review_profile((relay or upstream).server_port,output_cap=65536,stream_idle_ms=10000));patch.chmod(0o644)
        path="/opt/node-v24.20.0-linux-x64/bin:/usr/bin:/bin"
        env={"PATH":path,"HOME":str(home),"DSH_HOME":str(home/".dsh"),
             "DSH_MOCK_KEY":"loopback-only","LANG":"C.UTF-8","CI":"true",
             "DSH_PERMISSION_MODE":"read-only","DSH_TELEMETRY_MODE":"DISABLED"}
        args=["sudo","-n","-u","nobody","--","env","-i",*[f"{k}={v}" for k,v in env.items()],
              binary,"headless","--patch",str(patch),"--json","--permission-mode","read-only",
              "--approval-policy","never","Respond to this synthetic fixture."]
        proc=rec.run(args,cwd=repo,env={"PATH":path},timeout=30)
        finals=[e for _,e in rec.events if e.get("type")=="final"]
        final=finals[-1] if finals else {}
        observed=[{"type":e.get("type"),"usage":e["usage"]} for _,e in rec.events if "usage" in e]
        calls=[{k:c.get(k) for k in ("outcome","usage","stream_done","downstream_delivery","capture_status")} for c in rec.calls]
        result={"case":case,"guarded":guarded,"requests":len(seen),"exit":proc.returncode,
                "native_completed":native_completed(rec.events,proc.returncode,True),
                "final_text":final.get("text"),"final_reason":final.get("reason"),
                "native_usage":observed,"relay_calls":calls}
        return result


if __name__=="__main__":
    binary=str(Path(sys.argv[1]).resolve(strict=True))
    for case in ("normal","missing_usage","incomplete","multiple"):
        for guarded in (False,True):
            print(json.dumps(run(binary,case,guarded),ensure_ascii=False),flush=True)
