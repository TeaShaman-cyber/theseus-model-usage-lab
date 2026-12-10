"""Read-only native DSH resume after a rejected request; synthetic provider."""
from contextlib import ExitStack
import http.server
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading

from repository_review import review_profile
from reviewer_telemetry import Recorder, native_completed

MODEL = "deepseek-v4.1-flash-1017"


def run(binary):
    seen = []
    first = "ORIGINAL_TASK_MARKER: inspect fixture.txt"
    continuation = "CONTINUATION_MARKER: continue using existing evidence"
    marker = "SYNTHETIC_FILE_EVIDENCE"
    call_id = "fixture_read_1"

    class Provider(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            if self.path != "/v1/chat/completions" or len(seen) >= 5:
                self.send_error(400)
                return
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            seen.append(body)
            i = len(seen)
            if i == 2:
                raw = json.dumps({"error":{"message":"Synthetic validation error","type":"invalid_request_error"}}).encode()
                self.send_response(400)
                self.send_header("Content-Type","application/json")
                self.end_headers()
                self.wfile.write(raw)
                return
            delta = {"role":"assistant","content":"recovered"} if i > 2 else {
                "role":"assistant","tool_calls":[{"index":0,"id":call_id,"type":"function",
                    "function":{"name":"read","arguments":json.dumps({"file_path":"fixture.txt"})}}]}
            reason = "stop" if i > 2 else "tool_calls"
            common = {"id":"chatcmpl-fixture","object":"chat.completion.chunk","created":1,"model":MODEL}
            events = [dict(common,choices=[{"index":0,"delta":delta,"finish_reason":None}]),
                      dict(common,choices=[{"index":0,"delta":{},"finish_reason":reason}]),
                      dict(common,choices=[],usage={"prompt_tokens":12,"completion_tokens":2,"total_tokens":14})]
            raw = b"".join(b"data: "+json.dumps(e).encode()+b"\n\n" for e in events)+b"data: [DONE]\n\n"
            self.send_response(200)
            self.send_header("Content-Type","text/event-stream")
            self.end_headers()
            self.wfile.write(raw)

    with tempfile.TemporaryDirectory(prefix="dsh-recovery-science-") as directory, ExitStack() as stack:
        root=Path(directory);root.chmod(0o755)
        repo=root/"repo";repo.mkdir();(repo/"fixture.txt").write_text(marker+"\n")
        home=root/"home";home.mkdir(mode=0o700)
        subprocess.run(["sudo","-n","chown","nobody",str(home)],check=True)
        stack.callback(subprocess.run,["sudo","-n","rm","-rf","--",str(home)],check=True)
        server=http.server.HTTPServer(("127.0.0.1",0),Provider)
        thread=threading.Thread(target=server.serve_forever,kwargs={"poll_interval":.01},daemon=True);thread.start()
        stack.callback(server.server_close);stack.callback(thread.join,3);stack.callback(server.shutdown)
        patch=root/"review.patch.yml"
        patch.write_text(review_profile(server.server_port,output_cap=65536,stream_idle_ms=10000));patch.chmod(0o644)
        path="/opt/node-v24.20.0-linux-x64/bin:/usr/bin:/bin"
        env={"PATH":path,"HOME":str(home),"DSH_HOME":str(home/".dsh"),
             "DSH_MOCK_KEY":"loopback-only","LANG":"C.UTF-8","CI":"true",
             "DSH_PERMISSION_MODE":"read-only","DSH_TELEMETRY_MODE":"DISABLED"}
        args=["sudo","-n","-u","nobody","--","env","-i",*[f"{k}={v}" for k,v in env.items()],
              binary,"headless","--patch",str(patch),"--json","--permission-mode","read-only",
              "--approval-policy","never"]
        rec1=Recorder()
        p1=rec1.run(args+[first],cwd=repo,env={"PATH":path},timeout=30)
        sessions=[e["sessionId"] for _,e in rec1.events if e.get("type")=="session"]
        assert len(sessions)==1
        assert p1.returncode!=0 and len(seen)==2, (p1.returncode,len(seen))
        rec2=Recorder()
        p2=rec2.run(args+["--session-id",sessions[0],continuation],cwd=repo,env={"PATH":path},timeout=30)
        assert len(seen)==3, len(seen)
        def counts(req):
            messages=req["messages"]
            return {"original_user":sum(first in json.dumps(m) for m in messages if m.get("role")=="user"),
                    "continuation_user":sum(continuation in json.dumps(m) for m in messages if m.get("role")=="user"),
                    "read_result":sum(marker in json.dumps(m) for m in messages if m.get("role")=="tool"),
                    "read_call_id":sum(m.get("tool_call_id")==call_id for m in messages if m.get("role")=="tool")}
        result={"first_exit":p1.returncode,"resume_exit":p2.returncode,
                "same_session":any(e.get("type")=="session" and e.get("sessionId")==sessions[0] for _,e in rec2.events),
                "resume_completed":native_completed(rec2.events,p2.returncode,True),
                "requests":[counts(x) for x in seen],
                "source_unchanged":(repo/"fixture.txt").read_text()==marker+"\n"}
        return result


if __name__=="__main__":
    print(json.dumps(run(str(Path(sys.argv[1]).resolve(strict=True))),ensure_ascii=False))
