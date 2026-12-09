"""Compare native and observed handling of an intentionally incomplete mock SSE."""
import hashlib,http.server,json,os,subprocess,sys,threading
from contextlib import ExitStack
from pathlib import Path
P=Path(__file__).resolve().parent
UP=P/"upstream"
H=P/"relay-qualified/research/deepseek-harness"
sys.path[:0]=[str(H),str(UP/"tests"),str(UP/"src")]
from fakes import make_session
from freehand_relay import FreehandBudget,freehand_server,GLM_MODEL
from reviewer_telemetry import Recorder
from network_deadline import NetworkDeadlines
from freehand.runtime.calltrace import Reader

assert subprocess.check_output(["git","-C",str(UP),"rev-parse","HEAD"],text=True).strip()=="114545c3dfeaaa4c89a002c44178c88658ffd7d1"
assert subprocess.check_output(["git","-C",str(H),"rev-parse","HEAD"],text=True).strip()=="4428213b383bc85e0eeea1da71daee66d8f1865a"
os.umask(0o077)
O=P/"protocol-truncation"
O.mkdir()
RAW=b'data: {"choices":[{"index":0,"delta":{"content":"Synthetic final marker"},"finish_reason":null}]}\n\ndata: {"choices":[{"index":0,"delta":{},"finish_reason":"stop"}]}\n\n'
class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_POST(self):
        raw=self.rfile.read(int(self.headers["Content-Length"]))
        self.server.requests.append(raw)
        self.send_response(200)
        self.send_header("Content-Type","text/event-stream")
        self.send_header("Content-Length",str(len(RAW)))
        self.end_headers();self.wfile.write(RAW);self.wfile.flush()
def start(stack,s):
    t=threading.Thread(target=s.serve_forever,daemon=True);t.start()
    stack.callback(s.server_close);stack.callback(t.join,3);stack.callback(s.shutdown)

def run(arm):
    root=O/arm;root.mkdir();custody=root/"custody";custody.mkdir()
    with ExitStack() as stack:
        upstream=http.server.HTTPServer(("127.0.0.1",0),Handler)
        upstream.requests=[];start(stack,upstream)
        port=upstream.server_port
        rec=Recorder()
        if arm=="relay":
            budget=FreehandBudget(rec,output_cap=4096,max_requests=1,mock=True)
            relay=freehand_server(budget,custody,mock_port=port,deadlines=NetworkDeadlines(5,5,10))
            start(stack,relay);port=relay.server_port
        s=make_session(root,f"http://127.0.0.1:{port}/v1",provider="openai-chat",model=GLM_MODEL,
            auth="none",reasoning_effort=None,request_extra={"reasoning_effort":"high"},send_reasoning=True,
            max_output_tokens=4096,max_turns=1,request_max_retries=0,stream_max_retries=0,
            unbounded_connection_retries=False,stream_idle_timeout_ms=10000,compaction={"enabled":False})
        (s/"task.md").write_text("Synthetic transport test only.\n")
        proc=subprocess.run([sys.executable,"-I","-B",str(s/"src/agent.py")],
            cwd=root/"work",env={"PATH":"/usr/bin:/bin","HOME":str(root),"LANG":"C.UTF-8",
                                "FREEHAND_SESSION":str(s)},capture_output=True,timeout=25)
        (root/"stderr.txt").write_bytes(proc.stderr);(root/"stdout.txt").write_bytes(proc.stdout)
        meta=json.loads((s/".state/meta.json").read_bytes())
        assert len(upstream.requests)==1
        (root/"provider-observed.json").write_bytes(upstream.requests[0])
        (root/"provider-emitted.sse").write_bytes(RAW)
        row={"arm":arm,"native_status":meta["status"],"exit":proc.returncode,"provider_requests":1,
             "native_accepted_final":meta.get("finish_summary")=="Synthetic final marker"}
        if arm=="relay":
            d,=custody.iterdir()
            term=json.loads((d/"wire-terminal.json").read_bytes())
            assert (d/"provider-response.sse").read_bytes()==RAW
            assert term["response_sha256"]==hashlib.sha256(RAW).hexdigest()
            assert not term["stream_done"] and not (d/"provider-final.json").exists()
            assert not row["native_accepted_final"]
            row.update(terminal=term["stream_done"],durable_final=False,wire_preserved=True)
        return row
report={"kind":"scripted malformed protocol, no inference","arms":[run("direct"),run("relay")]}
(O/"report.json").write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps(report,indent=2))
