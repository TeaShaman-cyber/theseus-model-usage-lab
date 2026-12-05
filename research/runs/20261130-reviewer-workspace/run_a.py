"""Complete previously interrupted a pair, no retries or fallback."""
import json
from pathlib import Path
import subprocess
import time
from provider_experiment import prepare_context, run, source, digest
from reviewer_telemetry import Recorder, finish_attempt
from test_packet import witness

ROOT=Path(__file__).resolve().parent
HEAD="1e58d1d4b81280df6aa718d63278acbef4a85228"

def save(path,row):
    temp=path.with_suffix(".tmp")
    temp.write_text(json.dumps(row,indent=2,sort_keys=True,allow_nan=False)+"\n")
    temp.replace(path)

def main():
    if subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()!=HEAD:
        raise ValueError("unexpected execution head")
    plan=json.loads(Path("research/runs/20261130-reviewer-context-ab/plan.json").read_text())
    for value in (True,False):
        if witness(source("a"),value)!=int(value):
            raise ValueError("witness mismatch")
    for mode in ("full","selected"):
        v=prepare_context("a",mode)
        expected=next(r for r in plan["cells"] if r["case"]=="a" and r["evidence"]==mode)
        if expected["prompt_sha256"]!=digest(v.prompt):
            raise ValueError("prompt drift")
        with (ROOT/f"{mode}.started").open("x") as f:
            f.write(str(time.time_ns())+"\n")
        rec=Recorder()
        row,call=run(v,authorized=True)
        row["execution_head"]=HEAD
        path=ROOT/f"a-{mode}.json"
        save(path,row)
        rec.calls.append(call)
        row["telemetry"]=finish_attempt(rec,row,mode="direct",scope="PUBLICATION_SAFE")
        save(path,row)
        print(json.dumps(row),flush=True)

if __name__=="__main__":
    main()
