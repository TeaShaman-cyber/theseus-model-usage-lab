"""Native DSH read-only post-tool crash control. Not an external-effect test."""
from contextlib import ExitStack
import http.server, json, os, signal, subprocess, sys, tempfile, threading, time
from pathlib import Path
from repository_review import review_profile
from reviewer_telemetry import Recorder, native_completed

MODEL="deepseek-v4.1-flash-1017"
MARKER="SYNTHETIC_FILE_EVIDENCE"

def run(binary, trial):
    requests=[]
    reached=threading.Event()
    release=threading.Event()
    phase=1
    class Provider(http.server.BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def do_POST(self):
            body=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            has=any(m.get("role")=="tool" and MARKER in str(m.get("content")) for m in body["messages"])
            requests.append({"phase":phase,"read_receipt_visible":has})
            if phase==1 and len(requests)==2:
                reached.set()
                release.wait(20)
                return
            if len(requests)>5:
                self.send_error(400);return
            delta={"role":"assistant","content":"completed"} if has else {"role":"assistant","tool_calls":[{"index":0,"id":"read_"+str(len(requests)),"type":"function","function":{"name":"read","arguments":json.dumps({"file_path":"fixture.txt"})}}]}
            reason="stop" if has else "tool_calls"
            common={"id":"fixture","object":"chat.completion.chunk","created":1,"model":MODEL}
            events=[dict(common,choices=[{"index":0,"delta":delta,"finish_reason":None}]),dict(common,choices=[{"index":0,"delta":{},"finish_reason":reason}]),dict(common,choices=[],usage={"prompt_tokens":12,"completion_tokens":2,"total_tokens":14})]
            raw=b"".join(b"data: "+json.dumps(e).encode()+b"\n\n" for e in events)+b"data: [DONE]\n\n"
            self.send_response(200);self.send_header("Content-Type","text/event-stream");self.end_headers();self.wfile.write(raw)
    with tempfile.TemporaryDirectory(prefix="dsh-read-crash-") as directory, ExitStack() as stack:
        root=Path(directory);root.chmod(0o755)
        repo=root/"repo";repo.mkdir();(repo/"fixture.txt").write_text(MARKER+"\n")
        home=root/"home";home.mkdir(mode=0o700)
        subprocess.run(["sudo","-n","chown","nobody",str(home)],check=True)
        stack.callback(subprocess.run,["sudo","-n","rm","-rf","--",str(home)],check=True)
        server=http.server.ThreadingHTTPServer(("127.0.0.1",0),Provider)
        thread=threading.Thread(target=server.serve_forever,kwargs={"poll_interval":.01},daemon=True);thread.start()
        stack.callback(server.server_close);stack.callback(thread.join,3);stack.callback(server.shutdown);stack.callback(release.set)
        patch=root/"review.patch.yml"
        patch.write_text(review_profile(server.server_port,output_cap=65536,stream_idle_ms=10000));patch.chmod(0o644)
        path="/opt/node-v24.20.0-linux-x64/bin:/usr/bin:/bin"
        env={"PATH":path,"HOME":str(home),"DSH_HOME":str(home/".dsh"),"DSH_MOCK_KEY":"loopback-only","LANG":"C.UTF-8","CI":"true","DSH_PERMISSION_MODE":"read-only","DSH_TELEMETRY_MODE":"DISABLED"}
        prefix=["sudo","-n","-u","nobody","--","env","-i",*[f"{k}={v}" for k,v in env.items()]]
        args=[binary,"headless","--patch",str(patch),"--json","--permission-mode","read-only","--approval-policy","never"]
        wrapper="import os,sys,pathlib; pathlib.Path(sys.argv[1]).write_text(str(os.getpid())); os.execv(sys.argv[2],sys.argv[2:])"
        pidfile=home/"fixture.pid"
        p=subprocess.Popen(prefix+["/usr/bin/python3","-B","-c",wrapper,str(pidfile)]+args+["Inspect fixture.txt once."],cwd=repo,env={"PATH":path},stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        try:
            assert reached.wait(15),"did not reach second provider call"
            assert requests==[{"phase":1,"read_receipt_visible":False},{"phase":1,"read_receipt_visible":True}],requests
            pid=int(subprocess.check_output(prefix+["/bin/cat",str(pidfile)],text=True))
            assert p.poll() is None
            subprocess.run(["sudo","-n","-u","nobody","--","/bin/kill","-KILL",str(pid)],check=True)
            out,err=p.communicate(timeout=10)
        finally:
            release.set()
            if p.poll() is None:
                p.kill();p.communicate(timeout=5)
        events=[json.loads(line) for line in out.splitlines() if line.startswith("{")]
        session=next(e["sessionId"] for e in events if e.get("type")=="session")
        assert p.returncode!=0
        phase=2
        rec=Recorder()
        result=rec.run(prefix+args+["--session-id",session,"Continue using existing evidence."],cwd=repo,env={"PATH":path},timeout=30)
        same=any(e.get("type")=="session" and e.get("sessionId")==session for _,e in rec.events)
        return {"trial":trial,"initial_exit":p.returncode,"resume_exit":result.returncode,"same_session":same,"resume_completed":native_completed(rec.events,result.returncode,True),"requests":requests,"read_invocations_inferred_from_script":sum(not r["read_receipt_visible"] for r in requests),"source_unchanged":(repo/"fixture.txt").read_text()==MARKER+"\n"}

if __name__=="__main__":
    for i in range(1,4): print(json.dumps(run(str(Path(sys.argv[1]).resolve(strict=True)),i)),flush=True)
