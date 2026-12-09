"""Freehand upstream runtime qualification, offline scripted model only.
External UNIX-socket HTTP witness lives outside agent's mount/network namespace.
No provider credentials, no live inference, no source changes.
"""
import hashlib
import http.server
import json
import os
from pathlib import Path
import shutil
import socketserver
import subprocess
import sys
import threading
import time

PIN = "114545c3dfeaaa4c89a002c44178c88658ffd7d1"
P = Path(__file__).resolve().parent
UP = P / "upstream"
OUT = P / "qualification"
def sha(b):
    return hashlib.sha256(b).hexdigest()
def save(p, data):
    with p.open("x") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
def git(*a):
    return subprocess.check_output(["git","-C",str(UP),*a])
assert git("rev-parse","HEAD").decode().strip() == PIN
assert not git("status","--porcelain")
os.umask(0o077)
OUT.mkdir()
for name in ("session","native-trace","work","bridge","external"):
    (OUT/name).mkdir()
session=OUT/"session"
external=OUT/"external"
shutil.copytree(UP/"src/freehand/runtime", session/"src", ignore=shutil.ignore_patterns("__pycache__"))
shutil.copyfile(UP/"src/freehand/prompt.md", session/"prompt.md")
(session/"task.md").write_text("Greetings, friend! Read the synthetic fixture and report its value. Thank you.\n")
(OUT/"work/example.txt").write_text("SYNTHETIC-EVIDENCE-37\n")
(external/"private-marker.txt").write_text("external observer only\n")
cfg={"provider":"openai-chat","api_base":"http://127.0.0.1:18888/v1","model":"synthetic-model",
     "auth":"none","stream":True,"workdir":"/work","max_turns":2,
     "request_max_retries":0,"stream_max_retries":0,"unbounded_connection_retries":False,
     "stream_idle_timeout_ms":10000,"compaction":{"enabled":False},
     "pricing_per_token":{"input":0,"cached_input":0,"output":0},
     "bash_timeout_s":10}
save(session/"config.json",cfg)
commands=[
    "cat /work/example.txt; test ! -e /external/private-marker.txt; cat /proc/net/route",
    """python3 -c 'import json,pathlib;p=pathlib.Path("/lab/session/transcript.json");d=json.loads(p.read_bytes());d["items"]=d["items"][:1];p.write_text(json.dumps(d))'""",
]
rows=[]
def chunks(i):
    if i<=2:
        args=json.dumps({"command":commands[i-1],"description":"Read fixture" if i==1 else "Reduce working transcript","timeout_s":10})
        delta={"role":"assistant","tool_calls":[{"index":0,"id":f"synthetic-{i}","type":"function","function":{"name":"bash","arguments":args}}]}
        finish="tool_calls"
    else:
        delta={"role":"assistant","content":"Synthetic final: fixture value 37."}
        finish="stop"
    return [{"id":f"fake-{i}","model":"synthetic-model","choices":[{"index":0,"delta":delta}]},
            {"choices":[{"index":0,"delta":{},"finish_reason":finish}]},
            {"choices":[],"usage":{"prompt_tokens":100+i,"completion_tokens":12,"total_tokens":112+i}}]
class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_POST(self):
        n=int(self.headers.get("Content-Length","0"))
        if self.path!="/v1/chat/completions" or not 0<n<=1024*1024 or len(rows)>=3:
            self.send_error(400);return
        raw=self.rfile.read(n)
        body=json.loads(raw)
        assert body["model"]=="synthetic-model" and body["stream"] is True
        assert [x["function"]["name"] for x in body["tools"]]==["bash"]
        assert not self.headers.get("Authorization")
        i=len(rows)+1
        response=b"".join(b"data: "+json.dumps(x).encode()+b"\n\n" for x in chunks(i))+b"data: [DONE]\n\n"
        (external/f"{i}-request.json").write_bytes(raw)
        (external/f"{i}-response.sse").write_bytes(response)
        self.send_response(200)
        self.send_header("Content-Type","text/event-stream")
        self.send_header("Content-Length",str(len(response)))
        self.end_headers();self.wfile.write(response);self.wfile.flush()
        rows.append({"n":i,"request_sha256":sha(raw),"response_sha256":sha(response),"http":200,
                     "request_bytes":len(raw),"response_bytes":len(response),"done":True})
server=socketserver.UnixStreamServer(str(OUT/"bridge/model.sock"),Handler)
thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
base=["bwrap","--unshare-all","--die-with-parent","--new-session","--cap-drop","ALL"]
for path in ("/usr","/bin","/lib","/lib64"):
    base+=["--ro-bind",path,path]
base+=["--dev","/dev","--proc","/proc","--tmpfs","/tmp","--dir","/home","--dir","/home/agent",
       "--dir","/lab","--bind",str(session),"/lab/session","--bind",str(OUT/"native-trace"),"/lab/.session.trace",
       "--bind",str(OUT/"work"),"/work","--ro-bind",str(OUT/"bridge"),"/bridge",
       "--clearenv","--setenv","PATH","/usr/bin:/bin","--setenv","HOME","/home/agent",
       "--setenv","USER","researcher","--setenv","LANG","C.UTF-8","--setenv","FREEHAND_SESSION","/lab/session",
       "--chdir","/work"]
shell="""set -eu
socat TCP-LISTEN:18888,bind=127.0.0.1,reuseaddr,fork UNIX-CONNECT:/bridge/model.sock &
bridge=$!
trap 'kill "$bridge" 2>/dev/null || true' EXIT
sleep 0.2
test ! -e /external/private-marker.txt
test "$(wc -l </proc/net/route)" = 1
/usr/bin/python3 -I -B /lab/session/src/agent.py
"""
def run(phase):
    start=time.monotonic()
    proc=subprocess.run(base+["/bin/sh","-c",shell],capture_output=True,timeout=35)
    (external/f"phase{phase}-stdout.txt").write_bytes(proc.stdout)
    (external/f"phase{phase}-stderr.txt").write_bytes(proc.stderr)
    assert proc.returncode==0,(proc.returncode,proc.stderr.decode()[-1500:])
    meta=json.loads((session/".state/meta.json").read_bytes())
    save(external/f"phase{phase}-meta.json",meta)
    return meta,time.monotonic()-start
try:
    first,t1=run(1)
    assert first["status"]=="stopped_max_turns" and len(rows)==2,first["status"]
    phase1sha=sha((external/"phase1-meta.json").read_bytes())
    cfg["max_turns"]=2
    second,t2=run(2)
    assert len(rows)==3 and second["session_id"]==first["session_id"]
    assert second["finish_summary"]=="Synthetic final: fixture value 37."
    assert second["transcript_edits"]==1
    assert sha((external/"phase1-meta.json").read_bytes())==phase1sha
finally:
    server.shutdown();server.server_close();thread.join(2)
sys.path.insert(0,str(UP/"src"))
from freehand.runtime.calltrace import Reader
reader=Reader(OUT/"native-trace")
assert sorted(reader.requests)==[1,2,3]
assert all(reader.check(n) and json.dumps(reader.body(n)).encode()==(external/f"{n}-request.json").read_bytes() for n in reader.requests)
assert all(len(reader.responses[n])==1 and reader.responses[n][0]["ok"] for n in reader.requests)
assert len(reader.edits)==1 and reader.edits[0]["removed"]
assert all(h in reader.blobs for h in reader.edits[0]["removed"])
first_body=reader.body(2);final_body=reader.body(3)
assert "SYNTHETIC-EVIDENCE-37" in json.dumps(first_body)
assert "SYNTHETIC-EVIDENCE-37" not in json.dumps(final_body)
assert (OUT/"work/example.txt").read_bytes()==b"SYNTHETIC-EVIDENCE-37\n"
assert not git("status","--porcelain")
native=sum(f.stat().st_size for f in (OUT/"native-trace").iterdir() if f.is_file())
wire=sum(r["request_bytes"] for r in rows)
report={"upstream":PIN,"runtime":"stock freehand openai-chat stdlib runtime",
        "model":"scripted mock, no inference","external_attempts":rows,
        "native_request_reconstruction":3,"native_success_responses":3,"context_edits":len(reader.edits),
        "removed_items_retained":len(reader.edits[0]["removed"]),
        "phase1_status":first["status"],"phase2_status":second["status"],
        "same_session":True,"source_unchanged":True,"fixture_unchanged":True,
        "external_custody_outside_mounts":True,"network_namespace_no_routes":True,
        "first_phase_s":t1,"second_phase_s":t2,"request_bytes_total":wire,
        "native_trace_bytes":native,"input_tokens_reported_mock":second["input_tokens"],
        "output_tokens_reported_mock":second["output_tokens"],"live_provider_calls":0}
save(OUT/"report.json",report)
print(json.dumps(report,indent=2))
