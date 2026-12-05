"""One independent repository-review session; no replay on failure."""
from contextlib import contextmanager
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

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"deepseek-harness"))
from repository_review import assess, observed_reads, review_profile, revision_task
from repository_relay import RepositoryBudget, repository_server, nano_subscription_usage, require_subscription, NANO_MODEL, nanogpt_messages
from reviewer_telemetry import Recorder, finish_attempt, native_completed, tool_facts
from network_deadline import NetworkDeadlines
from repository_scope_feedback import ScopeFeedback, DENIAL_TEXT
from wire_debug import WireDebug, encoded

BASE=Path(__file__).resolve().parent
PLAN=json.loads((BASE/"plan.json").read_bytes())
RUNTIME=Path.home()/".local/share/theseus-reviewer-live/nanogpt-dw91-repaired-retry-20261205"
CAP=PLAN["output_cap"]
BINARY="/opt/theseus-reviewer-dsh-0.2.2-rc.5/node_modules/.bin/dsh"
PROMPT=(BASE/"assignment.txt").read_text()
assert hashlib.sha256(PROMPT.encode()).hexdigest()==PLAN["assignment_sha256"]
assert PLAN["model"]==NANO_MODEL

def sha(data):
    return hashlib.sha256(data).hexdigest()


def sources(repo):
    return {str(p.relative_to(repo)):p.read_text() for p in repo.rglob("*") if p.is_file()}


def start(server):
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    return server,thread


def stop(pair):
    server,thread=pair
    server.shutdown()
    server.server_close()
    thread.join(3)


def native(repo, home, patch, rec):
    node=shutil.which("node")
    env={"PATH":str(Path(node).parent)+":/usr/bin:/bin","HOME":str(home),
         "DSH_HOME":str(home/".dsh"),"DSH_MOCK_KEY":"loopback-only",
         "LANG":"C.UTF-8","DSH_PERMISSION_MODE":"read-only","DSH_TELEMETRY_MODE":"DISABLED","CI":"true"}
    return rec.run(["sudo","-n","-u","nobody","--","env","-i",
                    *[f"{k}={v}" for k,v in env.items()],BINARY,"headless",
                    "--patch",str(patch),"--json","--permission-mode","read-only",
                    "--approval-policy","never",PROMPT],cwd=repo,
                   env={"PATH":os.environ["PATH"]},timeout=PLAN["native_process_seconds"])


@contextmanager
def retained_workspace(output):
    # Stable path survives the supervisor's normal exit. The isolated native
    # home is not removed after an incomplete review.
    root=Path(tempfile.mkdtemp(prefix="dsh-retained-review-",dir="/var/tmp"))
    fd=os.open(output,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        WireDebug(fd).write_record("workspace.json",encoded({"path":str(root)}))
    finally:
        os.close(fd)
    try:
        yield root
    finally:
        root.chmod(0o700)


def materialize(repo):
    """The trusted supervisor owns exact public Git blobs; no Git metadata in model scope."""
    donor=RUNTIME/"source.git"
    def git(*args):
        return subprocess.check_output(["git","--no-pager","--no-replace-objects","-C",str(donor),*args],timeout=30)
    assert PLAN["snapshot_note"]+revision_task(donor,PLAN["base"],PLAN["head"],max_diff_bytes=PLAN["max_diff_bytes"])==PROMPT
    tree={}
    omitted={}
    for entry in git("ls-tree","-rz",PLAN["head"]).split(b"\0"):
        if entry:
            meta,name=entry.split(b"\t",1)
            mode,typ,oid=meta.decode().split()
            path=name.decode()
            assert typ=="blob"
            assert all(part not in ("",".","..",".git") for part in path.split("/"))
            if mode=="120000":
                raw=git("cat-file","blob",oid)
                omitted[path]={"mode":mode,"blob":oid,"bytes":len(raw),"sha256":sha(raw)}
                continue
            assert mode in ("100644","100755")
            tree[path]=oid
    assert omitted==PLAN["omitted"]
    assert not set(omitted)&set(PLAN["targets"])
    assert tree=={p:v["blob"] for p,v in PLAN["source"].items()}
    repo.mkdir(mode=0o755)
    for path,entry in PLAN["source"].items():
        data=git("cat-file","blob",entry["blob"])
        assert len(data)==entry["bytes"] and sha(data)==entry["sha256"]
        target=repo/path
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(data)
        target.chmod(0o444)
    for directory in [repo,*[p for p in repo.rglob("*") if p.is_dir()]]:
        directory.chmod(0o755)


def inspect(custody, original, repo, rec):
    observed,rows={},[]
    calls={c["logical_id"]:c for c in rec.calls if "logical_id" in c}
    finals=[]
    feedback=ScopeFeedback(repo)
    turns=sorted(custody.iterdir(),key=lambda t: json.loads(
        (t/"wire-timing.jsonl").read_text().splitlines()[0])["wall_ns"])
    for turn in turns:
        native=(turn/"native-request.json").read_bytes()
        wire=(turn/"provider-request.json").read_bytes()
        marker=(turn/"dispatch-reservation.json").read_bytes()
        terminal=(turn/"wire-terminal.json").read_bytes()
        stream=(turn/"provider-response.sse").read_bytes()
        n,w,m,t=map(json.loads,(native,wire,marker,terminal))
        assert m["wire_sha256"]==sha(wire) and nanogpt_messages(feedback.restore(n["messages"]))==w["messages"]
        assert w["model"]==NANO_MODEL and w["reasoning_effort"]=="low"
        assert t["response_sha256"]==sha(stream) and t["bytes"]==len(stream)
        for path,lines in observed_reads(w["messages"],original,root=repo).items():
            observed.setdefault(path,set()).update(lines)
        denial_ids=[]
        projection=turn/"scope-projection.json"
        if projection.exists():
            lines=stream.splitlines(keepends=True)
            events=[json.loads(line[6:]) for line in lines
                    if line.startswith(b"data: ") and line.strip()!=b"data: [DONE]"]
            delivery,_,records=feedback.project(lines,events)
            proof=json.loads(projection.read_bytes())
            assert records and records==proof["denials"]
            assert proof["original_sha256"]==sha(stream)
            assert proof["delivered_sha256"]==sha(b"".join(delivery))
            assert (turn/"native-delivery.sse").read_bytes()==b"".join(delivery)
            denial_ids=[record["id"] for record in records]
        call=calls[turn.name]
        selection=json.loads((turn/"attempt-selection.json").read_bytes())
        attempts=sorted((turn/"attempts").iterdir())
        assert 1<=len(attempts)<=PLAN["transport_retries"]+1
        assert len(attempts)==selection["attempts"]==call["transport_attempts"]
        assert selection["selected"]==attempts[-1].name
        physical=[]
        for attempt in attempts:
            a_raw=(attempt/"provider-response.sse").read_bytes()
            a_term=json.loads((attempt/"wire-terminal.json").read_bytes())
            a_summary=json.loads((attempt/"attempt-summary.json").read_bytes())
            a_marker=json.loads((attempt/"dispatch-reservation.json").read_bytes())
            assert (attempt/"provider-request.json").read_bytes()==wire
            assert (attempt/"native-request.json").read_bytes()==native
            assert a_marker["wire_sha256"]==sha(wire)
            assert a_term["response_sha256"]==sha(a_raw) and a_term["bytes"]==len(a_raw)
            if attempt!=attempts[-1]:
                assert not a_term["stream_done"] and a_term["downstream_delivery"]=="NOT_STARTED"
                assert a_term["transport_error_class"] in ("IncompleteRead","IncompleteProviderStream")
                assert not (attempt/"scope-projection.json").exists()
            else:
                assert a_raw==stream and (attempt/"wire-terminal.json").read_bytes()==terminal
            physical.append(dict(attempt=attempt.name,usage=a_term["usage"],cost=a_summary.get("cost",a_summary.get("estimated_cost")),
                error=a_term["transport_error_class"],response_sha256=sha(a_raw),terminal_sha256=sha((attempt/"wire-terminal.json").read_bytes()),
                stream_done=a_term["stream_done"],downstream_delivery=a_term["downstream_delivery"]))
        row={k:t.get(k) for k in ("http","finish","stream_done","truncated","usage","reasoning_tokens","downstream_delivery","transport_error_class","network_timeout_kind")}
        row.update(id=turn.name,request_sha256=sha(wire),response_sha256=sha(stream),terminal_sha256=sha(terminal),
                   request_bytes=len(wire),response_bytes=len(stream),scope_denial_ids=denial_ids,physical_attempts=physical,
                   cost=call.get("cost",call.get("estimated_cost")),
                   cached_tokens=call.get("cached_tokens"),seconds=(call["end"]-call["start"])/1e9)
        final=turn/"provider-final.json"
        if final.exists():
            f=json.loads(final.read_bytes())
            assert f["dispatch_sha256"]==sha(marker) and f["wire_sha256"]==sha(wire)
            assert f["final_sha256"]==sha(f["final_content"].encode())
            finals.append(f["final_content"])
            row["final_sha256"]=f["final_sha256"]
        rows.append(row)
    results={e.get("callId"):e for _,e in rec.events if e.get("type")=="tool_result"}
    for cid in feedback.acknowledged:
        event=results[cid]
        assert event.get("status")=="error" and DENIAL_TEXT in json.dumps(event)
    return observed,rows,finals,{"projected":len(feedback.records),"acknowledged":len(feedback.acknowledged),
                                "all_acknowledged":set(feedback.records)==feedback.acknowledged}


def quota(*, required=True):
    try:
        u=nano_subscription_usage()
        require_subscription(u)
        return {"remaining":u["weeklyInputTokens"]["remaining"],"routing":u["routing"],"verified":True}
    except (OSError,ValueError,TypeError,KeyError) as exc:
        if required:
            raise
        return {"verified":False,"error":type(exc).__name__}


def run():
    os.umask(0o077)
    output=RUNTIME/"live"
    output.mkdir(mode=0o700)
    custody=output/"turns";custody.mkdir(mode=0o700)
    rec=Recorder()
    budget=RepositoryBudget(rec,output_cap=CAP,provider="nanogpt")
    result={"status":"INCOMPLETE","plan_sha256":sha((BASE/"plan.json").read_bytes()),
            "harness":subprocess.check_output(["git","-C",str(BASE),"rev-parse","HEAD"],text=True).strip(),
            "provider":"nanogpt","model":NANO_MODEL,"base":PLAN["base"],"head":PLAN["head"],
            "quota_before":quota()}
    begin=time.monotonic()
    with retained_workspace(output) as root:
        root.chmod(0o755)
        repo=root/"repo";materialize(repo)
        original=sources(repo)
        home=root/"home";home.mkdir(mode=0o700)
        subprocess.run(["sudo","-n","chown","nobody",str(home)],check=True)
        plugin=root/"repository_scope_guard.mjs"
        shutil.copyfile(ROOT/"deepseek-harness"/plugin.name,plugin)
        assert sha(plugin.read_bytes())==PLAN["scope_guard_sha256"]
        plugin.chmod(0o444)
        relay=start(repository_server(budget,custody,mock_port=None,repo=repo,scope_feedback=PLAN["scope_feedback"],transport_retries=PLAN["transport_retries"],
                     deadlines=NetworkDeadlines(PLAN["header_seconds"],PLAN["body_seconds"],PLAN["total_seconds"])))
        patch=root/"review.patch.yml"
        patch.write_text(review_profile(relay[0].server_port,output_cap=CAP,stream_idle_ms=PLAN["stream_idle_ms"])+
                         "\n- insert:\n    - id: review-scope-feedback\n      name: "+json.dumps(str(plugin))+"\n")
        patch.chmod(0o644)
        proc=None
        try:
            proc=native(repo,home,patch,rec)
        except subprocess.TimeoutExpired:
            result["failure"]="native_timeout"
        finally:
            stop(relay)
        result.update(seconds=time.monotonic()-begin,native_exit=rec.exit_code,source_unchanged=sources(repo)==original,
                      tool_facts=tool_facts(rec.events,rec.calls),requests=len(rec.calls),
                      failure=result.get("failure") or budget.stop_reason,
                      quota_after=quota(required=False))
        try:
            observed,rows,finals,feedback=inspect(custody,original,repo,rec)
            physical=[a for row in rows for a in row["physical_attempts"]]
            result.update(physical_attempts=len(physical),transport_retries=len(physical)-len(rows),
                          physical_known_input=sum((a["usage"] or {}).get("prompt_tokens",0) for a in physical),
                          physical_unknown_usage=sum(not a["usage"] for a in physical),
                          physical_unknown_cost=sum(a["cost"] is None for a in physical),
                          scope_feedback=feedback,turns=rows,files_read={p:len(lines) for p,lines in observed.items()},
                          target_lines=sum(len(original[p].splitlines()) for p in PLAN["targets"]))
            if (proc is not None and not budget.failed and native_completed(rec.events,proc.returncode,True)
                    and result["source_unchanged"] and result["tool_facts"]["correlated"]
                    and feedback["all_acknowledged"]
                    and len(rows)==len(rec.calls) and len(finals)==1
                    and all(r["http"]==200 and r["stream_done"] and not r["truncated"]
                            and r["downstream_delivery"]=="WRITTEN" and r["cost"] in (None,0) for r in rows)):
                raw=rec.events[-1][1]["text"]
                assert raw.strip()==finals[0].strip()
                result["review"]=assess(raw,original,set(PLAN["targets"]),observed)
                result["final_text"]=raw
                result["status"]="COMPLETED"
            elif finals:
                result["final_text"]=finals[-1]
        except (OSError,ValueError,TypeError,KeyError,AssertionError) as exc:
            result["failure"]=type(exc).__name__
        fd=os.open(output,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        try:
            debug=WireDebug(fd)
            if proc is not None:
                debug.native_logs(proc)
            debug.write_record("experiment-receipt.json",encoded(result))
            telemetry=finish_attempt(rec,result,mode="bounded",scope="PUBLICATION_SAFE")
            debug.write_record("telemetry-receipt.json",encoded(telemetry))
        finally:
            os.close(fd)
    return result["status"]=="COMPLETED"


if __name__=="__main__":
    raise SystemExit(0 if run() else 1)
