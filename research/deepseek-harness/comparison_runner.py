"""Run one native comparison arm. Default is local scripted upstream."""
import argparse
import hashlib
import http.server
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
import time
from unittest.mock import patch

from bounded_keyless import upstream
from evidence_workspace import create, validate_result
from native_comparison import (ComparisonBudget, ComparisonHandler, FIXTURE,
                               FILE, TASK, adjudicate, expected_line, witness)
from reviewer_telemetry import Recorder, finish_attempt, project
from workspace_keyless import profile_text, result_rows

ROOT=Path(__file__).resolve().parent
SHA=hashlib.sha256(FIXTURE.encode()).hexdigest()


def profile(arm, port, root, repo):
    if arm=="sql":
        for name in ("evidence_workspace.py","workspace_stdio.py"):
            shutil.copyfile(ROOT/name,root/name)
        db=root/"evidence.db"
        create(db,FIXTURE,SHA)
        db.chmod(0o444)
        text=profile_text(port,root/"workspace_stdio.py",db,repo)
    else:
        db=repo/FILE
        db.write_text(FIXTURE)
        text=(ROOT/"live.patch.yml").read_text().replace("MOCK_PORT",str(port))
    text=text.replace('reasoning: "off"',"reasoning: low")
    text=text.replace("thinkingFormat: deepseek","thinkingFormat: deepseek\n          supportsReasoningEffort: true")
    return text,db


def read_evidence(messages, arm, calls):
    """Only credit evidence returned for correlated, admitted tool calls."""
    seen=set()
    for call in calls:
        for cid,name in call["proposed"]:
            if arm=="sql" and name.endswith(("__read","__search")):
                rows=result_rows(messages,cid)
                seen.update(r["line_no"] for r in validate_result(rows,FIXTURE,SHA))
            elif arm=="file" and name=="read":
                matches=[m for m in messages if m.get("role")=="tool" and m.get("tool_call_id")==cid]
                if len(matches)!=1:
                    raise ValueError("missing file result")
                content=matches[0].get("content")
                if isinstance(content,list):
                    content="\n".join(b.get("text","") for b in content if b.get("type")=="text")
                if not isinstance(content,str):
                    raise ValueError("invalid file result")
                seen.update(i for i,line in enumerate(FIXTURE.splitlines(),1) if line.strip() and line.strip() in content)
    return seen


class ObservedBudget(ComparisonBudget):
    def admit(self,body):
        row=super().admit(body)
        self.messages=body["messages"]
        return row


def native(binary,arm,budget,recorder):
    with tempfile.TemporaryDirectory(prefix="reviewer-ab-",ignore_cleanup_errors=True) as tmp:
        root=Path(tmp);root.chmod(0o755)
        repo=root/"repo";repo.mkdir()
        home=root/"home";home.mkdir(mode=0o700)
        subprocess.run(["sudo","-n","chown","nobody",str(home)],check=True)
        server=http.server.HTTPServer(("127.0.0.1",0),ComparisonHandler)
        server.budget=budget
        server.fixture_repo=repo
        server.provider_key="loopback-only"
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            text,db=profile(arm,server.server_port,root,repo)
            before=hashlib.sha256(db.read_bytes()).hexdigest()
            config=root/"review.patch.yml";config.write_text(text)
            node=shutil.which("node")
            env={"PATH":str(Path(node).parent)+":/usr/bin:/bin","HOME":str(home),
                 "DSH_HOME":str(home/".dsh"),"DSH_MOCK_KEY":"loopback-only",
                 "LANG":"C.UTF-8","DSH_PERMISSION_MODE":"read-only",
                 "DSH_TELEMETRY_MODE":"DISABLED","CI":"true"}
            proc=recorder.run(["sudo","-n","-u","nobody","--","env","-i",
                *[f"{k}={v}" for k,v in env.items()],binary,"headless","--patch",str(config),
                "--json","--permission-mode","read-only","--approval-policy","never",TASK],
                cwd=repo,env={"PATH":os.environ["PATH"]},timeout=190)
            return proc,hashlib.sha256(db.read_bytes()).hexdigest()==before
        finally:
            server.shutdown();server.server_close();thread.join(3)
            subprocess.run(["sudo","-n","rm","-rf","--",str(home)],check=True)


def summarize(arm,budget,recorder,proc,unchanged):
    events=recorder.events
    final=events[-1][1] if events else {}
    row={"arm":arm,"source_sha256":SHA,"status":"INCOMPLETE","requests":budget.requests,
         "unchanged":unchanged,"exit":proc.returncode,"seconds":round((time.time_ns()-recorder.start)/1e9,3)}
    try:
        # The final model request contains only completed results from earlier calls.
        seen=read_evidence(budget.messages,arm,recorder.calls)
        row["seen_lines"]=sorted(seen)
        review=json.loads(final.get("text") or "null")
        row["review_correct"]=adjudicate(review,seen)
        if isinstance(review,dict) and set(review)=={"verdict","line","quote","trigger"}:
            row["review"]=review
    except (ValueError,TypeError,KeyError,AttributeError) as exc:
        row["validation_error"]=type(exc).__name__
    _,facts=project(events,recorder.calls,recorder.start,time.time_ns(),proc.returncode,
                    unchanged and not budget.failed,"a"*40,mode="bounded",mock=True)
    row["facts"]=facts
    if facts["completed"] and facts["correlated"] and facts["tool_errors"]==0 and row.get("review_correct") is not None:
        row["status"]="COMPLETED"
    return row


def scripted(arm):
    step=0
    def answer(body):
        nonlocal step
        step+=1
        if body["model"]!="deepseek-ai/DeepSeek-V4.1-Flash-1017":
            raise ValueError("incorrect provider model")
        if step==1:
            name,args=("read",{"file_path":"./"+FILE}) if arm=="file" else ("mcp__evidence__search",{"term":"seconds"})
        elif arm=="sql" and step==2:
            name,args="mcp__evidence__read",{"start":expected_line()-2,"end":expected_line()+1}
        else:
            return {"content":json.dumps({"verdict":"BUG","line":expected_line(),
                     "quote":FIXTURE.splitlines()[expected_line()-1].strip(),"trigger":True})},"stop"
        calls=[{"index":0,"id":f"probe_{step}","type":"function",
                "function":{"name":name,"arguments":json.dumps(args)}}]
        if arm=="sql" and step==1:
            calls.append({"index":1,"id":"probe_catalog","type":"function",
                          "function":{"name":"mcp__evidence__catalog","arguments":"{}"}})
        return {"tool_calls":calls},"tool_calls"
    return answer


def run(binary,arm,live=False):
    if not witness():
        raise ValueError("independent witness failed")
    recorder=Recorder()
    budget=ObservedBudget(arm,recorder)
    if live:
        proc,unchanged=native(binary,arm,budget,recorder)
    else:
        with patch("native_comparison.http.client.HTTPSConnection",upstream(scripted(arm))):
            proc,unchanged=native(binary,arm,budget,recorder)
    row=summarize(arm,budget,recorder,proc,unchanged)
    row["mock"]=not live
    if live:
        row["telemetry"]=finish_attempt(recorder,row,mode="bounded",scope="SYNTHETIC_FIXTURE")
    return row


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary")
    parser.add_argument("arm",choices=("file","sql"))
    parser.add_argument("--receipt",type=Path,required=True)
    parser.add_argument("--authorized-live",action="store_true")
    args=parser.parse_args()
    # Claim the receipt once, before any request. Never silently retry a cell.
    with args.receipt.open("x") as f:
        f.write('{"status":"STARTED"}\n')
    row=run(str(Path(args.binary).resolve()),args.arm,args.authorized_live)
    tmp=args.receipt.with_suffix(".tmp")
    tmp.write_text(json.dumps(row,indent=2,sort_keys=True)+"\n")
    tmp.replace(args.receipt)
    print(json.dumps(row))
    if row["status"]!="COMPLETED":
        raise SystemExit(1)


if __name__=="__main__":
    main()
