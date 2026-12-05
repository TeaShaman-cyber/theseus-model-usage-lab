"""Admit at most one new frozen slot per model, only after prior terminal verification."""
import json
from pathlib import Path
import subprocess
from verify import verify

ROOT=Path(__file__).resolve().parent
PROJECT=ROOT.parent.parent.parent
TERMINAL=ROOT.parent/"20261204-attempt-lifecycle/terminal.py"
HARNESS=PROJECT/"research/deepseek-harness"

def main():
    rows=verify(ROOT)
    active_models=set()
    schedule=json.loads((ROOT/"schedule.json").read_text())["order"]
    for s,x in zip(schedule,rows):
        if x["state"] in ("COMPLETE","UNSTARTED"):
            continue
        if x["state"] not in ("RESERVED","DISPATCHED","RESPONSE_UNVERIFIED"):
            raise SystemExit("Admission stopped: prior attempt not verified complete")
        unit="mul-coverage-"+x["id"]+".service"
        if subprocess.run(["systemctl","--user","is-active","--quiet",unit]).returncode:
            raise SystemExit("Admission stopped: unverified attempt is not active")
        active_models.add(s["model"])
    if any(x.get("cost",0)>0 or x.get("estimated_cost",0)>0 for x in rows):
        raise SystemExit("Admission stopped: nonzero reported cost")
    schedule=json.loads((ROOT/"schedule.json").read_text())["order"]
    for model in ("super","lightning"):
        if model in active_models: continue
        r=next((x for x,v in zip(schedule,rows) if x["model"]==model and v["state"]=="UNSTARTED"),None)
        if r is None: continue
        slot=ROOT/"slots"/r["id"]
        assert not any((slot/p).exists() for p in ("admission.json","dispatch.json","result.json","process-terminal.json"))
        with (slot/"admission.json").open("x") as f:
            json.dump({"plan_sha256":r["plan_sha256"],"wire_sha256":r["wire_sha256"],"status":"RESERVED_ONE_ATTEMPT"},f);f.write("\n")
        cmd=["systemd-run","--user","--quiet","--unit=mul-coverage-"+r["id"],
             "--property=RuntimeMaxSec=330s","--property=TimeoutStopSec=5s",
             "--property=ExecStopPost=/usr/bin/python3 -B "+str(TERMINAL)+" "+str(slot),
             "--setenv=PYTHONPATH="+str(HARNESS),"/usr/bin/python3","-B",str(slot/"probe.py")]
        result=subprocess.run(cmd,capture_output=True,text=True)
        print(r["id"],"start_exit",result.returncode)
        if result.returncode: raise SystemExit("Admission stopped: launch error, do not replay reserved slot")
if __name__=="__main__": main()
