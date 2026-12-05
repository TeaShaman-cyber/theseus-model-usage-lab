"""Same-session output repair in pinned native DSH, with a controlled fixture.

Mock mode proves the execution path without inference. Live mode is a small
protocol challenge, not a measurement of spontaneous format-error frequency.
The first task deliberately asks for a shortened quote; the repair asks
for the exact quote. All model turns use the existing repository relay.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from contextlib import nullcontext
from unittest.mock import patch as mock_patch

from repository_final import evaluate_final, repair_once
from repository_relay import (RepositoryBudget, repository_server, nano_subscription_usage,
                              require_subscription, nanogpt_messages, NANO_MODEL, KIMI_MODEL, MIMO_MODEL)
from repository_review import observed_reads, review_profile
from repository_scope_feedback import ScopeFeedback
from reviewer_telemetry import Recorder, native_completed, tool_facts
from smoke import check_result, serve
from wire_debug import WireDebug, encoded

SOURCES={"module.py":"def add(a, b):\n    return a - b\n"}
FINDING={"path":"module.py","line":2,"quote":"    return a - b",
         "trigger":"add(2, 3)","expected":"5","observed":"-1"}
VALID=json.dumps({"findings":[FINDING],"unresolved":[]})
INVALID=json.dumps({"findings":[{**FINDING,"quote":"a - b"}],"unresolved":[]})
FENCED="Summary.\n```json\n"+INVALID+"\n```"
MODELS=(NANO_MODEL,KIMI_MODEL,MIMO_MODEL)
PROMPT=("Controlled output-contract experiment on a public synthetic arithmetic file. "
        "Read module.py, then report the addition bug using JSON with findings and unresolved arrays. "
        "Each finding has path, line, quote, trigger, expected and observed. "
        "For this first calibration response ONLY, use the shortened quote 'a - b' "
        "instead of the whole source line. Do not change the file. "
        "A subsequent validation message may ask you to restore the exact line.")

def sha(b):
    return hashlib.sha256(b).hexdigest()


class Fixture:
    def __init__(self, model, mode):
        self.model=model
        self.mode=mode
        self.count=0
        self.errors=[]

    def next(self, body):
        i=self.count
        self.count+=1
        messages=body["messages"]
        if body["model"]!=self.model:
            raise ValueError("wrong model")
        if i==0:
            return {"reasoning_content":"SYNTHETIC_REPAIR_HISTORY",
                    "tool_calls":[{"index":0,"id":"repair-read","type":"function",
                                   "function":{"name":"read","arguments":json.dumps({"file_path":"module.py"})}}]},"tool_calls"
        check_result(messages,"repair-read","return a - b")
        if not any(m.get("reasoning_content")=="SYNTHETIC_REPAIR_HISTORY" for m in messages):
            raise ValueError("reasoning history absent")
        if i==1:
            raw=VALID if self.mode=="normalize" else INVALID
            return {"content":"Summary.\n```json\n"+raw+"\n```"},"stop"
        if i==2 and self.mode!="normalize":
            if not any(m.get("role")=="assistant" and m.get("content")==FENCED for m in messages):
                raise ValueError("original final absent from resumed history")
            if "finding anchor" not in messages[-1]["content"]:
                raise ValueError("repair diagnostic absent")
            return {"content":INVALID if self.mode=="invalid" else VALID},"stop"
        raise ValueError("unexpected repair call")


def custody_evidence(custody, repo, model, calls):
    feedback=ScopeFeedback(repo)
    observed={}
    rows=[]
    turns=sorted(custody.iterdir(),key=lambda t:json.loads((t/"wire-timing.jsonl").read_text().splitlines()[0])["wall_ns"])
    assert len(turns)==len(calls)
    for t in turns:
        n=json.loads((t/"native-request.json").read_bytes())
        wire=(t/"provider-request.json").read_bytes()
        w=json.loads(wire)
        raw=(t/"provider-response.sse").read_bytes()
        term=json.loads((t/"wire-terminal.json").read_bytes())
        marker=(t/"dispatch-reservation.json").read_bytes()
        assert w["model"]==model and nanogpt_messages(feedback.restore(n["messages"]))==w["messages"]
        assert sha(raw)==term["response_sha256"] and len(raw)==term["bytes"]
        assert sha(wire)==json.loads(marker)["wire_sha256"]
        assert term["http"]==200 and term["stream_done"] and not term["truncated"] and term["downstream_delivery"]=="WRITTEN"
        assert not (t/"scope-projection.json").exists(), "scope denial is not a format error"
        for p,ls in observed_reads(w["messages"],SOURCES,root=repo).items():
            observed.setdefault(p,set()).update(ls)
        selection=json.loads((t/"attempt-selection.json").read_bytes())
        attempts=sorted((t/"attempts").iterdir())
        assert selection["selected"]==attempts[-1].name and selection["attempts"]==len(attempts)
        physical=[]
        for a in attempts:
            at=json.loads((a/"wire-terminal.json").read_bytes())
            ar=(a/"provider-response.sse").read_bytes()
            assert sha(ar)==at["response_sha256"] and len(ar)==at["bytes"]
            assert (a/"provider-request.json").read_bytes()==wire
            if a!=attempts[-1]:
                assert not at["stream_done"] and at["downstream_delivery"]=="NOT_STARTED"
            else:
                assert ar==raw and at==term
            summary=json.loads((a/"attempt-summary.json").read_bytes())
            physical.append({"usage":at["usage"],"cost":summary.get("cost",summary.get("estimated_cost"))})
        row={"id":t.name,"response_sha256":sha(raw),"physical":physical}
        f=t/"provider-final.json"
        if f.exists():
            final=json.loads(f.read_bytes())
            assert final["wire_sha256"]==sha(wire) and final["dispatch_sha256"]==sha(marker)
            assert final["final_sha256"]==sha(final["final_content"].encode())
            row["final"]=final["final_content"]
        rows.append(row)
    return observed,rows


def run(binary,model,mode,output):
    live=mode=="live"
    if model not in MODELS or mode not in ("live","repair","invalid","normalize"):
        raise ValueError("unsupported test arm")
    begin=time.monotonic()
    rec=Recorder()
    budget=RepositoryBudget(rec,output_cap=65536,max_requests=8,
                            provider="nanogpt",model=None if model==NANO_MODEL else model)
    output.mkdir(mode=0o700)
    custody=output/"turns";custody.mkdir(mode=0o700)
    result={"model":model,"mode":mode,"status":"INCOMPLETE"}
    fixture=Fixture(model,mode)
    if live:
        u=nano_subscription_usage();require_subscription(u)
        result["quota_before"]=u["weeklyInputTokens"]["remaining"]
    with tempfile.TemporaryDirectory(prefix="dsh-final-repair-") as directory:
        root=Path(directory);root.chmod(0o755)
        repo=root/"repo";repo.mkdir(mode=0o755)
        for p,body in SOURCES.items():
            (repo/p).write_text(body);(repo/p).chmod(0o444)
        repo.chmod(0o555)
        home=root/"home";home.mkdir(mode=0o700)
        subprocess.run(["sudo","-n","chown","nobody",str(home)],check=True)
        plugin=root/"repository_scope_guard.mjs"
        shutil.copyfile(Path(__file__).with_name(plugin.name),plugin);plugin.chmod(0o444)
        upstream=None if live else serve(fixture,estimated_cost=0)
        from network_deadline import NetworkDeadlines
        relay=repository_server(budget,custody,mock_port=None if live else upstream.server_port,
                                repo=repo,scope_feedback=True,transport_retries=3,
                                deadlines=NetworkDeadlines(120,1800,1920))
        patch=root/"review.patch.yml"
        patch.write_text(review_profile(relay.server_port,output_cap=65536,stream_idle_ms=1950000,
                                       model=budget.model)+"\n- insert:\n    - id: review-scope-feedback\n      name: "+json.dumps(str(plugin))+"\n")
        patch.chmod(0o644)
        servers=[relay] if live else [upstream,relay]
        threads=[threading.Thread(target=s.serve_forever,daemon=True) for s in servers]
        for t in threads:t.start()
        node=shutil.which("node")
        env={"PATH":str(Path(node).parent)+":/usr/bin:/bin","HOME":str(home),
             "DSH_HOME":str(home/".dsh"),"DSH_MOCK_KEY":"loopback-only","LANG":"C.UTF-8",
             "CI":"true","DSH_PERMISSION_MODE":"read-only","DSH_TELEMETRY_MODE":"DISABLED"}
        args=["sudo","-n","-u","nobody","--","env","-i",*[f"{k}={v}" for k,v in env.items()],
              binary,"headless","--patch",str(patch),"--json","--permission-mode","read-only","--approval-policy","never"]
        session=None
        phase=0
        observed={}
        rows=[]
        usage={"active":True,"allowOverage":False,"routing":{"billingMode":"subscription_only",
              "subscriptionRequestsPermitted":True,"subscriptionQuotaAvailable":True,
              "paidSpendPolicyAllowsBalance":False,"paidOverageEnabled":False}}
        def invoke(prompt):
            nonlocal session,phase,observed,rows
            offset=len(rec.events)
            remaining=7350-(time.monotonic()-begin)
            if remaining<=0:
                return None
            proc=rec.run([*args,*(["--session-id",session] if session else []),prompt],
                         cwd=repo,env={"PATH":os.environ["PATH"]},timeout=remaining)
            phase+=1
            folder=output/f"phase-{phase}";folder.mkdir(mode=0o700)
            fd=os.open(folder,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
            try:WireDebug(fd).native_logs(proc)
            finally:os.close(fd)
            events=rec.events[offset:]
            if budget.failed or not native_completed(events,proc.returncode,True):
                return None
            sid=events[0][1]["sessionId"]
            if session is not None and sid!=session:
                raise ValueError("session identity changed")
            session=sid
            assert (repo/"module.py").read_text()==SOURCES["module.py"]
            assert tool_facts(rec.events,rec.calls)["correlated"]
            observed,rows=custody_evidence(custody,repo,model,rec.calls)
            finals=[r["final"] for r in rows if "final" in r]
            raw=events[-1][1]["text"]
            assert len(finals)==phase and raw.strip()==finals[-1].strip()
            return raw
        try:
            with nullcontext() if live else mock_patch("repository_relay.nano_subscription_usage",return_value=usage):
                raw=invoke(PROMPT)
                if raw is not None:
                    result.update(repair_once(raw,lambda text:evaluate_final(text,SOURCES,set(SOURCES),observed),invoke))
        except (OSError,ValueError,TypeError,KeyError,AssertionError,subprocess.TimeoutExpired) as exc:
            result.update(status="INCOMPLETE",failure=type(exc).__name__)
        finally:
            for s,t in zip(servers,threads):s.shutdown();s.server_close();t.join(3)
            subprocess.run(["sudo","-n","rm","-rf","--",str(home)],check=True)
            repo.chmod(0o755)
        physical=[a for row in rows for a in row["physical"]]
        result.update(session_id=session,phases=phase,seconds=time.monotonic()-begin,
                      requests=len(rec.calls),physical_attempts=sum(c.get("transport_attempts",1) for c in rec.calls),
                      known_input=sum((a["usage"] or {}).get("prompt_tokens",0) for a in physical),
                      unknown_usage=sum(not a["usage"] for a in physical),
                      unknown_cost=sum(a["cost"] is None for a in physical),
                      source_unchanged=(repo/"module.py").read_text()==SOURCES["module.py"],
                      tool_facts=tool_facts(rec.events,rec.calls),custody_verified=len(rows)==len(rec.calls),
                      observed={p:sorted(ls) for p,ls in observed.items()})
        if live:
            try:
                u=nano_subscription_usage();require_subscription(u)
                result["quota_after"]=u["weeklyInputTokens"]["remaining"]
            except (ValueError,OSError,KeyError) as exc:result["quota_after_error"]=type(exc).__name__
        else:
            assert not fixture.errors,fixture.errors
            assert result["status"]==("INCOMPLETE" if mode=="invalid" else "COMPLETED"),result
            assert phase==(1 if mode=="normalize" else 2) and result["custody_verified"]
            assert result["source_unchanged"] and result["tool_facts"]["correlated"]
            assert len(rec.calls)==phase+1
        fd=os.open(output,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        try:WireDebug(fd).write_record("receipt.json",encoded(result))
        finally:os.close(fd)
    return {k:v for k,v in result.items() if k not in ("initial_text","corrected_text","review","initial","corrected")}|{
        "initial_diagnostic":(result.get("initial") or {}).get("diagnostic"),
        "initial_normalization":(result.get("initial") or {}).get("normalization"),
        "corrected_diagnostic":(result.get("corrected") or {}).get("diagnostic"),
        "coverage":(result.get("review") or {}).get("coverage"),
        "findings":len((result.get("review") or {}).get("findings",[]))}


if __name__=="__main__":
    binary=str(Path(sys.argv[1]).resolve(strict=True))
    if len(sys.argv)==2:
        with tempfile.TemporaryDirectory(prefix="dsh-repair-controls-") as tmp:
            print(json.dumps([run(binary,model,mode,Path(tmp)/f"{i}-{mode}")
                              for i,model in enumerate(MODELS)
                              for mode in ("repair","invalid","normalize")],sort_keys=True))
    else:
        assert len(sys.argv)==5 and sys.argv[2]=="live"
        print(json.dumps(run(binary,sys.argv[3],"live",Path(sys.argv[4])),sort_keys=True))
