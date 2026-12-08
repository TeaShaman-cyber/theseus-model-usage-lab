"""Retained native lifecycle qualification on a synthetic arithmetic fixture.
Two separate launcher invocations, loopback provider only; no real inference.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading

H = Path(__file__).resolve().parents[2] / "deepseek-harness"
sys.path.insert(0,str(H))
from repository_review_keyless import Mock, SOURCES, TARGET, CAP, FINDING
from repository_review import read_manifest_sources, review_profile
from repository_relay import RepositoryBudget, repository_server, REQUEST_BYTES
from reviewer_telemetry import Recorder, native_completed, tool_facts
from review_recovery import recover_run, digest
from smoke import serve

NODE = "/opt/node-v24.20.0-linux-x64/bin"
BINARY = "/opt/theseus-reviewer-dsh-0.2.2-rc.5/node_modules/.bin/dsh"
ASSIGNMENT = ("Greetings, friend! Review the synthetic arithmetic module against "
              "its tests and documentation. Return findings and unresolved arrays. "
              "Thank you for your work.")
CONTINUATION = ("Thank you, friend. Continue the same review using the evidence "
                "already gathered; return the complete JSON review.")
PINS = {k: {"bytes":len(v.encode()),"sha256":digest(v.encode())} for k,v in SOURCES.items()}

def load(p):
    return json.loads(p.read_bytes())

def save(p, obj):
    with p.open("x") as f:
        json.dump(obj,f,indent=2,ensure_ascii=False)

def native_files(home):
    # Synthetic native state is read as its existing unprivileged owner.
    script = """import pathlib,hashlib,json,sys
root=pathlib.Path(sys.argv[1])
rows={}
for p in sorted(root.rglob('*')):
    if p.is_symlink(): raise ValueError('unexpected symlink in fixture state')
    if p.is_file(): rows[str(p.relative_to(root))]=hashlib.sha256(p.read_bytes()).hexdigest()
print(json.dumps(rows,sort_keys=True))
"""
    return json.loads(subprocess.check_output(
        ["sudo","-n","-u","nobody","--","/usr/bin/python3","-B","-c",script,str(home)]))

class Scripted(Mock):
    def reasoning(self,index):
        return "Synthetic reasoning continuity marker. "+str(index)

def captures(path):
    rows=[]
    for p in sorted(path.iterdir(),key=lambda x:load_first(x/"wire-timing.jsonl")["wall_ns"]):
        wire=(p/"provider-request.json").read_bytes()
        raw=(p/"provider-response.sse").read_bytes()
        term=(p/"wire-terminal.json").read_bytes()
        t=json.loads(term)
        assert load(p/"dispatch-reservation.json")["wire_sha256"]==digest(wire)
        assert t["response_sha256"]==digest(raw) and t["bytes"]==len(raw)
        assert t["stream_done"] and t["http"]==200 and not t["truncated"]
        assert t["downstream_delivery"]=="WRITTEN"
        final=p/"provider-final.json"
        rows.append(dict(t,id=p.name,request_sha256=digest(wire),
                         terminal_sha256=digest(term),response_bytes=len(raw),
                         final_sha256=load(final)["final_sha256"] if final.exists() else None))
    return rows

def load_first(p):
    return json.loads(p.read_bytes().splitlines()[0])

def main(out, phase):
    os.umask(0o077)
    if phase==1:
        out.mkdir(mode=0o700,exist_ok=False)
        root=Path(tempfile.mkdtemp(prefix="dsh-retained-lifecycle-",dir="/var/tmp"))
        repo=root/"repo";repo.mkdir(mode=0o755)
        for k,v in SOURCES.items():
            f=repo/k;f.write_text(v);f.chmod(0o444)
        repo.chmod(0o555)
        home=root/"home";home.mkdir(mode=0o700)
        subprocess.run(["sudo","-n","chown","nobody",str(home)],check=True)
        save(out/"plan.json",{"root":str(root),"source":PINS,"assignment":ASSIGNMENT,
             "continuation":CONTINUATION,"phase_caps":[2,4]})
        prior=[];session=None;prior_prefix=[]
    else:
        plan=load(out/"plan.json");root=Path(plan["root"])
        assert root.parent==Path("/var/tmp") and root.name.startswith("dsh-retained-lifecycle-")
        assert root.is_dir() and not root.is_symlink()
        repo=root/"repo";home=root/"home"
        c=load(out/"checkpoint.json")
        assert c["plan_sha256"]==digest((out/"plan.json").read_bytes())
        assert c["phase1_sha256"]==digest((out/"phase1"/"result.json").read_bytes())
        first=load(out/"phase1"/"result.json")
        assert first["stop_reason"]=="request_budget_exhausted" and first["recovery"]["disposition"]=="NO_FINAL_LOCAL"
        prior=captures(out/"phase1"/"turns")
        assert prior==first["turns"] and len(prior)==2
        session=first["session_id"]
        prior_prefix=load(out/"phase1"/"turns"/prior[-1]["id"]/"provider-request.json")["messages"]
    root.chmod(0o755)
    try:
        assert read_manifest_sources(repo,PINS)==SOURCES
        if phase==2:
            assert native_files(home)==c["native_files"],"retained native state drift"
        dest=out/("phase"+str(phase));dest.mkdir(mode=0o700,exist_ok=False)
        custody=dest/"turns";custody.mkdir(mode=0o700)
        mock=Scripted("explore",long_reasoning=True)
        mock.assignment=ASSIGNMENT
        mock.count=len(prior)
        upstream=serve(mock,request_limit=REQUEST_BYTES)
        rec=Recorder()
        budget=RepositoryBudget(rec,output_cap=CAP,max_requests=2 if phase==1 else 4)
        relay=repository_server(budget,custody,mock_port=upstream.server_port,repo=repo,transport_retries=0)
        patch=root/"review.patch.yml"
        patch.write_text(review_profile(relay.server_port,output_cap=CAP));patch.chmod(0o644)
        env={"PATH":NODE+":/usr/bin:/bin","HOME":str(home),"DSH_HOME":str(home/".dsh"),
             "DSH_MOCK_KEY":"loopback-only","LANG":"C.UTF-8","CI":"true",
             "DSH_PERMISSION_MODE":"read-only","DSH_TELEMETRY_MODE":"DISABLED"}
        args=["sudo","-n","-u","nobody","--","env","-i",*[f"{k}={v}" for k,v in env.items()],
              BINARY,"headless","--patch",str(patch),"--json","--permission-mode","read-only",
              "--approval-policy","never"]
        servers=(upstream,relay);threads=[threading.Thread(target=x.serve_forever,daemon=True) for x in servers]
        for t in threads:t.start()
        try:
            proc=rec.run(args+([ASSIGNMENT] if phase==1 else ["--session-id",session,CONTINUATION]),
                         cwd=repo,env={"PATH":env["PATH"]},timeout=100)
        finally:
            for s,t in zip(servers,threads):
                s.shutdown();s.server_close();t.join(3)
        (dest/"native-stdout.ndjson").write_text(proc.stdout or "")
        (dest/"native-stderr.txt").write_text(proc.stderr or "")
        rows=captures(custody);assert len(rows)==len(rec.calls)==len(budget.requests)
        assert mock.count==len(prior)+len(rows) and not mock.errors
        sid=rec.events[0][1]["sessionId"]
        prefix=prior_prefix
        for row in rows:
            msgs=load(custody/row["id"]/"provider-request.json")["messages"]
            assert msgs[:len(prefix)]==prefix,"prior model-visible history changed"
            prefix=msgs
        allrows=prior+rows
        def readturn(tid):
            d=custody/tid
            if not d.exists():d=out/"phase1"/"turns"/tid
            return tuple((d/k).read_bytes() for k in ("provider-request.json","provider-response.sse","wire-terminal.json"))
        result=recover_run({"status":"COMPLETED" if phase==2 else "INCOMPLETE","turns":allrows},readturn,
                           sources=SOURCES,targets={TARGET},root=repo)
        assert read_manifest_sources(repo,PINS)==SOURCES
        report={"phase":phase,"session_id":sid,"native_exit":proc.returncode,"stop_reason":budget.stop_reason,
                "turns":rows,"mock_requests":len(rows),"source_unchanged":True,"prefix_verified":True,
                "recovery":result,"tool_facts":tool_facts(rec.events,rec.calls)}
        if phase==1:
            assert proc.returncode!=0 and budget.stop_reason=="request_budget_exhausted" and len(rows)==2
            assert result["disposition"]=="NO_FINAL_LOCAL"
            files=native_files(home);assert files
            save(dest/"result.json",report)
            save(out/"checkpoint.json",{"phase1_sha256":digest((dest/"result.json").read_bytes()),
                "plan_sha256":digest((out/"plan.json").read_bytes()),"native_files":files})
        else:
            assert sid==session and native_completed(rec.events,proc.returncode,True)
            assert result["disposition"]=="RECOVERED_REVIEW" and result["review"]["findings"]==[FINDING]
            assert result["review"]["coverage"]=="TARGET_READ"
            assert len(rows)==4 and all(mock.reasoning_retained)
            assert any(m["role"]=="user" and m.get("content")==CONTINUATION for m in prefix)
            assert digest((out/"phase1"/"result.json").read_bytes())==c["phase1_sha256"]
            report["same_session"]=True
            report["prior_reasoning_retained"]=mock.reasoning_retained
            save(dest/"result.json",report)
        print(json.dumps({k:v for k,v in report.items() if k not in ("turns","recovery","tool_facts")} | {
            "disposition":result["disposition"],"coverage":(result["review"] or {}).get("coverage")},indent=2))
    finally:
        root.chmod(0o700)

if __name__=="__main__":
    main(Path(sys.argv[1]).resolve(),int(sys.argv[2]))
