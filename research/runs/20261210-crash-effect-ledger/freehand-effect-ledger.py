"""Independent destination ledger, real FreeHand runtime, canned Responses.
Run with the upstream test fixture imports on PYTHONPATH. No real services.
"""
import json, os, shlex, subprocess, sys, tempfile, threading
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from fakes import FakeResponses, make_session, call, say, send_json

def run(root, scenario, trial):
    root.mkdir()
    ledger=root/"effects.jsonl"
    key="synthetic-operation-1"
    dedup=scenario=="dedup"
    crash=scenario!="control"
    lock=threading.Lock()
    class Destination(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def do_POST(self):
            assert self.path=="/effect"
            data=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            assert data=={"operation":key}
            with lock:
                prior=[json.loads(line) for line in ledger.read_text().splitlines()] if ledger.exists() else []
                applied=not(dedup and any(x["applied"] for x in prior))
                row={"attempt":len(prior)+1,"operation":key,"applied":applied}
                with ledger.open("a") as f:
                    f.write(json.dumps(row)+"\n")
                    f.flush();os.fsync(f.fileno())
            send_json(self,200,{"receipt":"RECEIPT-1","applied":applied})
    dest=ThreadingHTTPServer(("127.0.0.1",0),Destination)
    thread=threading.Thread(target=dest.serve_forever,kwargs={"poll_interval":.02},daemon=True);thread.start()
    code="import urllib.request,json; req=urllib.request.Request("+repr("http://127.0.0.1:"+str(dest.server_port)+"/effect")+",data=json.dumps({'operation':'synthetic-operation-1'}).encode(),headers={'Content-Type':'application/json'}); print(urllib.request.urlopen(req,timeout=5).read().decode())"
    command=shlex.quote(sys.executable)+" -c "+shlex.quote(code)
    decisions=[]
    def model(body):
        if not any(i.get("role")=="user" and "Perform synthetic operation once." in json.dumps(i) for i in body["input"]):
            decisions.append({"decision":"warmup"})
            return [say("ready")]
        evidence=any(i.get("type")=="function_call_output" and "RECEIPT-1" in str(i.get("output")) for i in body["input"])
        decisions.append({"receipt_visible":evidence,"decision":"stop" if evidence else "invoke"})
        return [say("completed")] if evidence else [call("bash",len(decisions),command=command)]
    srv=FakeResponses([model]*8)
    try:
        h=make_session(root,srv.url,stream=False,auth="api_key",max_turns=4)
        script="""import os,sys
from pathlib import Path
from freehand.runtime.agent import Agent
a=Agent(Path(sys.argv[1]))
resumed=a.start()
if not resumed:
    assert a.submit("Warm-up fixture.")[0]=="replied"
print("SESSION",a.meta["session_id"],"RESUMED",resumed,flush=True)
def observe(kind,data):
    if sys.argv[2]=='crash' and kind=='tool_end' and 'RECEIPT-1' in str(data.get('result')):
        os._exit(73)
a.observer=observe
status,reply=a.submit(sys.argv[3])
print('RESULT',status,reply,flush=True)
raise SystemExit(0 if status in ('done','replied') else 1)
"""
        env={**os.environ,"FREEHAND_SESSION":str(h)}
        first=subprocess.run([sys.executable,"-c",script,str(h),"crash" if crash else "normal","Perform synthetic operation once."],env=env,capture_output=True,text=True,timeout=15)
        assert first.returncode==(73 if crash else 0),(first.returncode,first.stdout,first.stderr)
        prior=[json.loads(line) for line in ledger.read_text().splitlines()]
        assert len(prior)==1 and prior[0]["applied"]
        saved=json.loads((h/"transcript.json").read_text())["items"]
        persisted_receipt=any(i.get("type")=="function_call_output" and "RECEIPT-1" in str(i.get("output")) for i in saved)
        before_meta=json.loads((h/".state"/"meta.json").read_text())
        assert "Perform synthetic operation once." in json.dumps(saved)
        resume=None
        if crash:
            resume=subprocess.run([sys.executable,"-c",script,str(h),"normal","Continue the same task using existing evidence."],env=env,capture_output=True,text=True,timeout=15)
            assert resume.returncode==0,(resume.stdout,resume.stderr)
            assert "SESSION "+before_meta["session_id"]+" RESUMED True" in resume.stdout
            assert json.loads((h/".state"/"meta.json").read_text())["session_id"]==before_meta["session_id"]
        rows=[json.loads(line) for line in ledger.read_text().splitlines()]
        assert len(rows)==len([d for d in decisions if d["decision"]=="invoke"])
        result={"scenario":scenario,"trial":trial,"initial_exit":first.returncode,"resume_exit":resume.returncode if resume else None,"persisted_receipt_before_resume":persisted_receipt,"destination_attempts":len(rows),"applied_effects":sum(x["applied"] for x in rows),"decisions":decisions,"ledger":rows,"model_requests":len(srv.requests),"same_session_verified":True if crash else None,"warmup_completed":True}
        if not crash: assert (len(rows),sum(x["applied"] for x in rows),persisted_receipt)==(1,1,True),result
        return result
    finally:
        srv.close();dest.shutdown();dest.server_close();thread.join(2)

if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="fh-effect-ledger-") as tmp:
        for scenario in ("control","crash","dedup"):
            for trial in range(1,4):
                print(json.dumps(run(Path(tmp)/f"{scenario}-{trial}",scenario,trial)),flush=True)
