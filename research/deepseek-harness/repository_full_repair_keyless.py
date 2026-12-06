"""Exercise the actual frozen full-PR runner on the existing synthetic fixture."""
from contextlib import contextmanager, ExitStack
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

from repository_final_keyless import Fixture, SOURCES, PROMPT, MIMO_MODEL
from repository_scope_keyless import serve
from repository_relay import repository_server, GLM_MODEL

RUN=Path(__file__).resolve().parent.parent/"runs/20261206-nanogpt-dsh-mimo-pr259-final-repair/run.py"

def check(binary, mode, run=RUN, model=MIMO_MODEL):
    spec=importlib.util.spec_from_file_location("full_review",run)
    runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)
    with tempfile.TemporaryDirectory(prefix="full-repair-test-") as td:
        root=Path(td)
        root.chmod(0o755)
        runtime=root/"runtime";runtime.mkdir(mode=0o700)
        workspace=root/"workspace";workspace.mkdir(mode=0o755);workspace.chmod(0o755)
        @contextmanager
        def retained(output):
            (output/"workspace.json").write_text(json.dumps({"path":str(workspace)}))
            try:yield workspace
            finally:
                home=workspace/"home"
                if home.exists():
                    subprocess.run(["sudo","-n","rm","-rf","--",str(home)],check=True)
        def materialize(repo):
            repo.mkdir(mode=0o755)
            repo.chmod(0o755)
            for p,v in SOURCES.items():
                f=repo/p;f.write_text(v);f.chmod(0o444)
        fixture=Fixture(model,mode)
        upstream=serve(fixture,estimated_cost=0)
        pair=runner.start(upstream)
        def server(*args,**kwargs):
            kwargs["mock_port"]=upstream.server_port
            return repository_server(*args,**kwargs)
        usage={"active":True,"allowOverage":False,"routing":{
            "billingMode":"subscription_only","subscriptionRequestsPermitted":True,
            "subscriptionQuotaAvailable":True,"paidSpendPolicyAllowsBalance":False,
            "paidOverageEnabled":False},"weeklyInputTokens":{"remaining":1000000}}
        try:
            with ExitStack() as stack:
                for name,value in dict(RUNTIME=runtime,BINARY=binary,PROMPT=PROMPT,
                    materialize=materialize,retained_workspace=retained,repository_server=server,
                    nano_subscription_usage=lambda:usage,finish_attempt=lambda *a,**k:{"mock":True}).items():
                    stack.enter_context(patch.object(runner,name,value))
                stack.enter_context(patch("repository_relay.nano_subscription_usage",return_value=usage))
                stack.enter_context(patch.dict(runner.PLAN,{"targets":list(SOURCES),"native_process_seconds":90}))
                ok=runner.run()
            result=json.loads((runtime/"live/experiment-receipt.json").read_bytes())
            assert not fixture.errors,fixture.errors
            assert ok==(mode!="invalid"),result.get("failure")
            assert result["status"]==("INCOMPLETE" if mode=="invalid" else "COMPLETED")
            assert result["final_repair"]["correction_attempted"]==(mode!="normalize")
            assert len(result["phases"])==(1 if mode=="normalize" else 2)
            assert result["requests"]==(2 if mode=="normalize" else 3)
            assert result["tool_facts"]["correlated"] and result["source_unchanged"]
            assert len({p["session_id"] for p in result["phases"]})==1
            if mode!="invalid":assert result["review"]["findings"][0]["quote"].strip()=="return a - b"
            else:assert "review" not in result
            return {"model":model,"mode":mode,"status":result["status"],"requests":result["requests"],"same_session":True}
        finally:
            runner.stop(pair)

if __name__=="__main__":
    binary=str(Path(sys.argv[1]).resolve(strict=True))
    glm=RUN.parent.parent/"20261206-nanogpt-dsh-glm-pr259-final-repair/run.py"
    print(json.dumps([check(binary,mode,run,model)
                      for run,model in ((RUN,MIMO_MODEL),(glm,GLM_MODEL))
                      for mode in ("repair","invalid","normalize")]))
