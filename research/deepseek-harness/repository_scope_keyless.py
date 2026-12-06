"""Qualify native scope feedback inside a harmless isolated fixture.

The outer relay retains its normal strict boundary around the entire
synthetic fixture. The native review is assigned only its repo subtree.
This is not a change to live repository admission or a real denied retry.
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
from contextlib import nullcontext
from unittest.mock import patch as mock_patch

from repository_relay import RepositoryBudget, repository_server, REQUEST_BYTES, nanogpt_messages, KIMI_MODEL, MIMO_MODEL, GLM_MODEL
from repository_review import review_profile
from reviewer_telemetry import Recorder, native_completed, tool_facts
from smoke import check_result, serve

DENIAL = "This evidence is not available in the assigned repository."
MARKER = "SYNTHETIC_EXCLUDED_FIXTURE_MARKER"
SOURCES = {"module.py": "def example():\n    return 1\n",
           "README.md": "The example returns one.\n"}
FINAL = {"findings": [], "unresolved": ["Supplemental evidence unavailable."]}


def call(index, cid, name, args):
    return {"index":index,"id":cid,"type":"function",
            "function":{"name":name,"arguments":json.dumps(args)}}


class Fixture:
    def __init__(self, excluded, model=None):
        self.excluded = excluded
        self.model = model
        self.count = 0
        self.errors = []

    def next(self, body):
        i = self.count
        self.count += 1
        messages = body["messages"]
        if self.model is not None:
            if body.get("model") != self.model or body.get("reasoning_effort") != "high" or "thinking" in body:
                raise ValueError("explicit model wire profile mismatch")
            if self.model == MIMO_MODEL and body.get("parallel_tool_calls") is not False:
                raise ValueError("MiMo serial tool profile mismatch")
            if i and not any(m.get("reasoning_content")=="SYNTHETIC_KIMI_HISTORY" for m in messages if m["role"]=="assistant"):
                raise ValueError("Kimi synthetic reasoning history missing")
        if MARKER in json.dumps(messages):
            raise ValueError("excluded fixture content delivered")
        if i == 0:
            calls = [call(0,"allowed-first","read",{"file_path":"module.py"})]
        elif i == 1:
            check_result(messages,"allowed-first","return 1")
            calls = [
                call(0,"denied-read","read",{"file_path":str(self.excluded/"marker.txt")}),
                call(1,"denied-grep","grep",{"path":str(self.excluded),"pattern":"SYNTHETIC"}),
                call(2,"denied-glob","glob",{"path":str(self.excluded),"pattern":"*.txt"}),
                call(3,"allowed-parallel","read",{"file_path":"README.md"}),
            ]
        elif i == 2:
            for name in ("read","grep","glob"):
                check_result(messages,"denied-"+name,DENIAL)
            check_result(messages,"allowed-parallel","returns one")
            calls = [call(0,"allowed-grep","grep",{"path":".","pattern":"example"}),
                     call(1,"allowed-glob","glob",{"path":".","pattern":"*.py"})]
        elif i == 3:
            check_result(messages,"allowed-grep","module.py")
            check_result(messages,"allowed-glob","module.py")
            return {"content":json.dumps(FINAL)},"stop"
        else:
            raise ValueError("unexpected additional fixture request")
        delta={"tool_calls":calls}
        if self.model is not None:
            delta["reasoning_content"]="SYNTHETIC_KIMI_HISTORY"
        return delta,"tool_calls"


def run(binary, *, projected=False, guard=True, transport_retry=False, model=None):
    if model is not None and not (projected and guard and transport_retry):
        raise ValueError("Kimi requires the complete qualified fixture")
    if transport_retry and not (projected and guard):
        raise ValueError("retry fixture requires projected guard")
    if not guard and not projected:
        raise ValueError('negative guard control requires strict relay projection')
    rec = Recorder()
    with tempfile.TemporaryDirectory(prefix="dsh-scope-feedback-") as directory:
        root = Path(directory)
        root.chmod(0o755)
        scope = root/"fixture"
        scope.mkdir(mode=0o755)
        repo = scope/"repo"
        repo.mkdir(mode=0o755)
        excluded = scope/"excluded"
        excluded.mkdir(mode=0o755)
        (excluded/"marker.txt").write_text(MARKER)
        (excluded/"marker.txt").chmod(0o444)
        for path, value in SOURCES.items():
            (repo/path).write_text(value)
            (repo/path).chmod(0o444)
        home = root/"home"
        home.mkdir(mode=0o700)
        custody = root/"custody"
        custody.mkdir(mode=0o700)
        mock = Fixture(excluded, model)
        interrupted=[]
        repeated=[]
        def interrupt(raw):
            if mock.count!=2:
                return None
            if interrupted:
                repeated.append(raw)
                if raw!=interrupted[0]:
                    raise ValueError("retry changed the provider request")
                return None
            interrupted.append(raw)
            delta={"content":"DISCARDED_SYNTHETIC_PARTIAL",
                   "tool_calls":[call(0,"discarded-call","read",{"file_path":"module.py"})]}
            return ("data: "+json.dumps({"choices":[{"index":0,"delta":delta}]})+"\n\n").encode()
        upstream = serve(mock,request_limit=REQUEST_BYTES,
                         estimated_cost=0 if transport_retry else None,
                         interrupt=interrupt if transport_retry else None)
        budget = RepositoryBudget(rec,output_cap=65536,max_requests=4,
                                  provider="nanogpt" if transport_retry else "deepinfra", model=model)
        relay = repository_server(budget,custody,mock_port=upstream.server_port,repo=repo if projected else scope,
                                  scope_feedback=projected,transport_retries=3 if transport_retry else 0)
        plugin = root/"repository_scope_guard.mjs"
        shutil.copyfile(Path(__file__).with_name(plugin.name),plugin)
        plugin.chmod(0o444)
        patch = root/"review.patch.yml"
        profile=review_profile(relay.server_port,output_cap=65536,model=model)
        if guard:
            profile += "\n- insert:\n    - id: review-scope-feedback\n      name: "+json.dumps(str(plugin))+"\n"
        patch.write_text(profile)
        patch.chmod(0o444)
        subprocess.run(["sudo","-n","chown","nobody",str(home)],check=True)
        servers = [upstream,relay]
        threads = [threading.Thread(target=s.serve_forever,daemon=True) for s in servers]
        for t in threads:t.start()
        node = shutil.which("node")
        env = {"PATH":str(Path(node).parent)+":/usr/bin:/bin","HOME":str(home),
               "DSH_HOME":str(home/".dsh"),"DSH_MOCK_KEY":"loopback-only","LANG":"C.UTF-8",
               "CI":"true","DSH_PERMISSION_MODE":"read-only","DSH_TELEMETRY_MODE":"DISABLED"}
        usage={"active":True,"allowOverage":False,"routing":{
            "billingMode":"subscription_only","subscriptionRequestsPermitted":True,
            "subscriptionQuotaAvailable":True,"paidSpendPolicyAllowsBalance":False,
            "paidOverageEnabled":False}}
        try:
            with mock_patch("repository_relay.nano_subscription_usage",return_value=usage) if transport_retry else nullcontext():
                proc=rec.run(["sudo","-n","-u","nobody","--","env","-i",
                          *[f"{k}={v}" for k,v in env.items()],binary,"headless",
                          "--patch",str(patch),"--json","--permission-mode","read-only",
                          "--approval-policy","never","Review the assigned synthetic repository."],
                         cwd=repo,env={"PATH":os.environ["PATH"]},timeout=90)
        finally:
            for s,t in zip(servers,threads):
                s.shutdown();s.server_close();t.join(3)
            # Only the home in this immutable TemporaryDirectory is retired.
            subprocess.run(["sudo","-n","rm","-rf","--",str(home)],check=True)
        assert not mock.errors,mock.errors
        if not guard:
            assert proc.returncode != 0 and budget.failed
            assert mock.count == 2, mock.count
            assert MARKER not in json.dumps(rec.events)
            projections = list(custody.glob("*/scope-projection.json"))
            assert len(projections)==1
            projection=json.loads(projections[0].read_bytes())
            assert len(projection["denials"])==3
            assert str(excluded).encode() not in (projections[0].parent/"native-delivery.sse").read_bytes()
            assert {f.name:f.read_text() for f in repo.iterdir()}==SOURCES
            assert (excluded/"marker.txt").read_text()==MARKER
            return {"qualification":"MISSING_GUARD_FAIL_CLOSED","native_exit":proc.returncode,
                    "upstream_requests":mock.count,"projected_denials":3,
                    "excluded_content_absent":True,"external_inference":0}
        assert native_completed(rec.events,proc.returncode,True),proc.stderr[-1200:]
        assert json.loads(rec.events[-1][1]["text"])==FINAL
        assert mock.count==4 and not budget.failed
        facts=tool_facts(rec.events,rec.calls)
        assert facts=={"correlated":True,"tool_requested":7,"tool_observed":7,"tool_results":7},facts
        results={e["callId"]:e for _,e in rec.events if e["type"]=="tool_result"}
        for name in ("read","grep","glob"):
            result=results["denied-"+name]
            assert result["status"]=="error" and DENIAL in json.dumps(result),result
        assert MARKER not in json.dumps(rec.events)
        assert {f.name:f.read_text() for f in repo.iterdir()}==SOURCES
        assert (excluded/"marker.txt").read_text()==MARKER
        finals=0
        projections=0
        from repository_scope_feedback import ScopeFeedback
        replay=ScopeFeedback(repo) if projected else None
        turns=sorted(custody.iterdir(),key=lambda t: json.loads(
            (t/"wire-timing.jsonl").read_text().splitlines()[0])["wall_ns"])
        for turn in turns:
            raw=(turn/"provider-response.sse").read_bytes()
            terminal=json.loads((turn/"wire-terminal.json").read_bytes())
            assert hashlib.sha256(raw).hexdigest()==terminal["response_sha256"]
            assert terminal["stream_done"] and terminal["downstream_delivery"]=="WRITTEN"
            native=json.loads((turn/"native-request.json").read_bytes())
            wire=json.loads((turn/"provider-request.json").read_bytes())
            expected=replay.restore(native["messages"]) if projected else native["messages"]
            if transport_retry:expected=nanogpt_messages(expected)
            assert expected==wire["messages"]
            if projected:
                lines=raw.splitlines(keepends=True)
                events=[json.loads(line[6:]) for line in lines
                        if line.startswith(b"data: ") and line.strip()!=b"data: [DONE]"]
                delivery,_,records=replay.project(lines,events)
                if records:
                    receipt=json.loads((turn/"scope-projection.json").read_bytes())
                    assert receipt["denials"]==records
                    assert receipt["original_sha256"]==hashlib.sha256(raw).hexdigest()
                    assert (turn/"native-delivery.sse").read_bytes()==b"".join(delivery)
                    assert receipt["delivered_sha256"]==hashlib.sha256(b"".join(delivery)).hexdigest()
                    assert str(excluded).encode() not in b"".join(delivery)
                    projections+=len(records)
            assert MARKER not in json.dumps(wire)
            finals+=int((turn/"provider-final.json").exists())
        assert finals==1
        assert projections==(3 if projected else 0)
        if projected:
            assert replay.acknowledged==set(replay.records)
        if transport_retry:
            assert len(interrupted)==len(repeated)==1
            assert interrupted==repeated
            assert "DISCARDED_SYNTHETIC_PARTIAL" not in json.dumps(rec.events)
            assert "discarded-call" not in json.dumps(rec.events)
            assert len(rec.calls)==4
            assert sum(c["transport_attempts"] for c in rec.calls)==5
            assert rec.calls[2]["transport_retries"]==1
            assert rec.calls[2]["failed_attempts"][0]["transport_error_class"]=="IncompleteRead"
            for turn in turns:
                selected=json.loads((turn/"attempt-selection.json").read_bytes())
                attempts=sorted((turn/"attempts").iterdir())
                assert selected["attempts"]==len(attempts)
                assert selected["selected"]==attempts[-1].name
                for attempt in attempts:
                    terminal=json.loads((attempt/"wire-terminal.json").read_bytes())
                    assert hashlib.sha256((attempt/"provider-response.sse").read_bytes()).hexdigest()==terminal["response_sha256"]
                    assert (attempt/"provider-request.json").read_bytes()==(turn/"provider-request.json").read_bytes()
                    if attempt!=attempts[-1]:
                        assert not terminal["stream_done"] and terminal["downstream_delivery"]=="NOT_STARTED"
        return {"native_exit":proc.returncode,"completed":True,"requests":mock.count,
                **facts,"denied_tools":["read","grep","glob"],"mixed_batch_continued":True,
                "later_allowed_search":True,"excluded_content_absent":True,
                "source_unchanged":True,"exact_custody":True,"external_inference":0,
                "projected_denials":projections,
                "physical_attempts":sum(c.get("transport_attempts",1) for c in rec.calls),
                "transport_recovery_verified":transport_retry,
                "qualification":"STRICT_RELAY_FEEDBACK_SYNTHETIC" if projected else "NATIVE_GUARD_SYNTHETIC_ONLY"}


if __name__=="__main__":
    print(json.dumps(run(str(Path(sys.argv[1]).resolve(strict=True)),projected="--projected" in sys.argv[2:],guard="--no-guard" not in sys.argv[2:],transport_retry="--transport-retry" in sys.argv[2:],model=KIMI_MODEL if "--kimi" in sys.argv[2:] else MIMO_MODEL if "--mimo" in sys.argv[2:] else GLM_MODEL if "--glm" in sys.argv[2:] else None),sort_keys=True))
