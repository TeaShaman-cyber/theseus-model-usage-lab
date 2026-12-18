"""Use the existing pinned native DSH relay on a sealed synthetic arithmetic fixture."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import urllib.parse
import urllib.error

HERE=Path(__file__).resolve().parent
HARNESS=HERE/"harness"
sys.path.insert(0,str(HARNESS))
from repository_relay import RepositoryBudget, repository_server, require_subscription, nano_subscription_usage, NANO_HOST, NANO_MODEL, GLM_MODEL, nanogpt_messages
from repository_review import review_profile, seal_snapshot, read_manifest_sources, observed_reads, assess
from reviewer_telemetry import Recorder, native_completed, tool_facts
from network_deadline import NetworkDeadlines
from prepare import sha,snapshot,base,head
import repository_relay as relay_module
HEAD=snapshot()

NODE_DIR="/opt/node-v24.20.0-linux-x64/bin"
DSH="/opt/theseus-reviewer-dsh-0.2.2-rc.5/node_modules/.bin/dsh"
PACKAGE="/opt/theseus-reviewer-dsh-0.2.2-rc.5/node_modules/@deepseek-ai/dsh/package.json"
ROOT=HERE/"data"
def load(p):return json.loads(p.read_bytes())
def save(p,x):
    with p.open("x") as f:json.dump(x,f,indent=2,ensure_ascii=False);f.write("\n")
def get(path):
    with urllib.request.urlopen("https://"+NANO_HOST+path,timeout=15) as r:return json.load(r)
def admit(model):
    usage=nano_subscription_usage();require_subscription(usage)
    rows=[r for r in get("/api/personalized/v1/models?detailed=true")["data"] if r["id"]==model]
    expected=2 if model==GLM_MODEL else 1
    assert len(rows)==1 and rows[0]["subscription"]["included"] is True and rows[0]["subscription"]["inputTokenMultiplier"]==expected
    return usage["weeklyInputTokens"]["remaining"]
def main(index):
    plan=load(HERE/"plan.json")
    key,arm=plan["order"][index]
    model=plan["models"][key]
    if key=="new":
        assert model=="deepseek/deepseek-v4.1-flash-1214:thinking"
        relay_module.NANO_MODEL=model
        relay_module.MODEL="deepseek-v4.1-flash-1214"
    else: assert model in (NANO_MODEL,GLM_MODEL)
    assert subprocess.check_output([NODE_DIR+"/node","-p","require("+json.dumps(PACKAGE)+").version"],text=True).strip()=="0.2.2-rc.5"
    os.umask(0o077)
    ROOT.mkdir(exist_ok=True,parents=True)
    name=key+"-"+arm
    for i in range(index):
        a,b=plan["order"][i]
        old=load(ROOT/(a+"-"+b)/"result.json")
        # No retry or additional dispatch after ambiguous billing or interrupted transport.
        assert old["status"]=="COMPLETED" and old["billing_verified"] and old["cost_usd"]==0
    before=admit(model)
    dest=ROOT/name;dest.mkdir()
    root=Path(tempfile.mkdtemp(prefix="dsh-native-context-",dir="/var/tmp"))
    root.chmod(0o755)
    repo=root/"repo";repo.mkdir()

    assert (base,head)==(plan["base"],plan["head"])
    task=plan["assignments"][arm]
    assert task==plan["assignments"][arm] and sha(task.encode())==plan["assignment_sha256"][arm]

    for path,s in HEAD.items():
        (repo/path).parent.mkdir(exist_ok=True,parents=True)
        (repo/path).write_text(s)
    sources=seal_snapshot(repo,plan["manifest"])
    assert sources==HEAD
    home=root/"home";home.mkdir(mode=0o700)
    subprocess.run(["sudo","-n","chown","nobody",str(home)],check=True)
    turns=dest/"turns";turns.mkdir()
    rec=Recorder()
    budget=RepositoryBudget(rec,provider="nanogpt",model=None if key!="glm" else model,
                             output_cap=plan["output_cap"],max_requests=plan["max_requests"])
    relay=repository_server(budget,turns,mock_port=None,repo=repo,transport_retries=0,
                            deadlines=NetworkDeadlines(45,180,200))
    patch=root/"review.patch.yml"
    patch.write_text(review_profile(relay.server_port,output_cap=plan["output_cap"],
                      model=None if key!="glm" else model,stream_idle_ms=215000))
    if key=="new":patch.write_text(patch.read_text().replace("flash-1017","flash-1214"))
    patch.chmod(0o444)
    env={"PATH":NODE_DIR+":/usr/bin:/bin","HOME":str(home),"DSH_HOME":str(home/".dsh"),
         "DSH_MOCK_KEY":"loopback-only","LANG":"C.UTF-8","CI":"true","DSH_PERMISSION_MODE":"read-only","DSH_TELEMETRY_MODE":"DISABLED"}
    cmd=["sudo","-n","-u","nobody","--","env","-i",*[k+"="+v for k,v in env.items()],
         DSH,"headless","--patch",str(patch),"--json","--permission-mode","read-only","--approval-policy","never",task]
    thread=threading.Thread(target=relay.serve_forever,daemon=True);thread.start()
    result=dict(model=model,arm=arm,status="INCOMPLETE",native_completed=False,root=str(root))
    start=time.monotonic()
    try:
        try:
            proc=rec.run(cmd,cwd=repo,env={"PATH":env["PATH"]},timeout=240)
            (dest/"native-stdout.ndjson").write_text(proc.stdout or "")
            (dest/"native-stderr.txt").write_text(proc.stderr or "")
            result["native_exit"]=proc.returncode
            result["native_completed"]=native_completed(rec.events,proc.returncode,True)
        except subprocess.TimeoutExpired:
            result["failure"]="native_timeout"
        result["seconds"]=round(time.monotonic()-start,3)
        result["facts"]=tool_facts(rec.events,rec.calls)
        result["source_unchanged"]=read_manifest_sources(repo,plan["manifest"])==sources
        entries=[];previous=[];observed={};matches=False
        for row in budget.requests:
            turn=turns/row["logical_id"]
            wire=(turn/"provider-request.json").read_bytes()
            terminal=load(turn/"wire-terminal.json")
            raw=(turn/"provider-response.sse").read_bytes()
            assert load(turn/"dispatch-reservation.json")["wire_sha256"]==sha(wire)
            assert terminal["response_sha256"]==sha(raw) and terminal["bytes"]==len(raw)
            body=json.loads(wire);messages=body["messages"]
            assert messages[:len(previous)]==previous
            if not entries:
                assert any(m["role"]=="user" and m["content"]==task for m in messages)
            previous=messages
            native=load(turn/"native-request.json")
            assert messages==nanogpt_messages(native["messages"])
            observed=observed_reads(messages,sources,root=repo)
            meta=load(turn/"provider-response-meta.json")
            rid=meta["headers"].get("X-Request-ID")
            bill={"verified":False}
            if rid:
                try:
                    b=get("/api/v1/usage/requests/"+urllib.parse.quote(rid,safe=""))
                    u=b["usage"]
                    bill={"verified":b["cost"]=="0" and u["input_tokens"]==terminal["usage"]["prompt_tokens"] and u["output_tokens"]==terminal["usage"]["completion_tokens"],"cost":b["cost"],"input_tokens":u["input_tokens"],"output_tokens":u["output_tokens"]}
                except (urllib.error.HTTPError,KeyError,TypeError) as exc:bill={"verified":False,"error":type(exc).__name__}
            final=turn/"provider-final.json"
            if final.exists():
                f=load(final)
                assert f["final_sha256"]==sha(f["final_content"].encode())
                matches=bool(result["native_completed"] and rec.events[-1][1].get("text","").strip()==f["final_content"].strip())
            entries.append(dict(request_sha256=sha(wire),response_sha256=sha(raw),request_bytes=len(wire),
                http=terminal["http"],finish=terminal["finish"],stream_done=terminal["stream_done"],
                truncated=terminal["truncated"],delivery=terminal["downstream_delivery"],
                usage={k:terminal["usage"].get(k) for k in ("prompt_tokens","completion_tokens","total_tokens","prompt_tokens_details")} if isinstance(terminal["usage"],dict) else None,
                billing=bill))
        result["turns"]=entries
        result["wire_verified"]=len(entries)==len(rec.calls)==len(budget.requests) and bool(entries)
        result["prefix_verified"]=True
        result["native_final_matches"]=matches
        result["observed"]={k:sorted(v) for k,v in observed.items()}
        result["billing_verified"]=bool(entries) and all(x["billing"]["verified"] for x in entries)
        result["cost_usd"]=0 if result["billing_verified"] else None
        result["quota_delta"]=before-admit(model)
        result["stop_reason"]=budget.stop_reason
        result["request_count"]=len(budget.requests)
        if result["native_completed"] and matches:
            raw=rec.events[-1][1]["text"]
            try:
                result["review"]=assess(raw,sources,{"docs/qa.md","src/theseus_semantic_evidence/evaluator.py","tests/test_evaluator.py"},observed)
            except (ValueError,TypeError,KeyError):
                result["review_error"]="invalid_or_unanchored_final"
        if (result["native_completed"] and matches and result["wire_verified"] and result["source_unchanged"] and result["facts"]["correlated"] and not budget.failed
            and all(x["http"]==200 and x["stream_done"] and not x["truncated"] and x["delivery"]=="WRITTEN" and x["finish"] in ("stop","tool_calls") for x in entries)):
            result["status"]="COMPLETED"
    except Exception as exc:
        result["failure"]=type(exc).__name__
        # Do not echo arbitrary model or source content in diagnostic errors.
        result["request_count"]=len(budget.requests)
    finally:
        relay.shutdown();relay.server_close();thread.join(3);root.chmod(0o700)
        save(dest/"result.json",result)

    public={k:v for k,v in result.items() if k!="root"}
    print(name,result["status"],result.get("billing_verified"),result.get("failure"),flush=True)
if __name__=="__main__":main(int(sys.argv[1]))
