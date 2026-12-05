"""Admit frozen review slots using the existing streaming probe/terminal receipts."""
import json
from pathlib import Path
import subprocess
import urllib.request
from verify import verify

ROOT=Path(__file__).resolve().parent
PROJECT=ROOT.parent.parent.parent
TERMINAL=ROOT.parent/"20261204-attempt-lifecycle/terminal.py"
HARNESS=PROJECT/"research/deepseek-harness"
PREFIX="mul-nanogpt-recovery-"

def main():
    plan=json.loads((ROOT/"schedule.json").read_text())
    rows=verify(ROOT)
    active=set()
    for s,x in zip(plan["order"],rows):
        slot=ROOT/"slots"/s["id"]
        result=slot/"result.json"
        if result.exists():
            d=json.loads(result.read_text())
            if any(isinstance(d.get(k),(float,int)) and d[k]>0 for k in ("cost","estimated_cost")):
                raise SystemExit("Admission stopped: positive reported cost")
        if x["state"] in ("COMPLETE","INCOMPLETE","UNSTARTED"):
            continue
        if x["state"] not in ("RESERVED","DISPATCHED","RESPONSE_UNVERIFIED","TERMINAL_UNVERIFIED"):
            raise SystemExit("Admission stopped: unknown state")
        unit=PREFIX+x["id"]+".service"
        state=subprocess.run(["systemctl","--user","show","--property=ActiveState","--value",unit],capture_output=True,text=True).stdout.strip()
        if state not in ("activating","active","deactivating","reloading"):
            raise SystemExit("Admission stopped: missing terminal evidence for "+x["id"])
        active.add(s["model"])
    with urllib.request.urlopen("https://nanogpt.int.exe.xyz/api/subscription/v1/usage",timeout=15) as response:
        u=json.load(response)
    r=u["routing"]
    if not (u["active"] is True and u["allowOverage"] is False and r["billingMode"]=="subscription_only" and r["paidSpendPolicyAllowsBalance"] is False and r["paidOverageEnabled"] is False and r["subscriptionQuotaAvailable"] is True):
        raise SystemExit("Admission stopped: subscription-only policy or quota not established")
    print("subscription_remaining",u["weeklyInputTokens"]["remaining"],"active",len(active))
    for s,x in zip(plan["order"],rows):
        if len(active)>=plan["max_concurrency"]:break
        if x["state"]!="UNSTARTED" or s["model"] in active:continue
        slot=ROOT/"slots"/s["id"]
        with (slot/"admission.json").open("x") as f:
            json.dump({"plan_sha256":s["plan_sha256"],"wire_sha256":s["wire_sha256"],"status":"RESERVED_ONE_ATTEMPT"},f);f.write("\n")
        cmd=["systemd-run","--user","--quiet","--unit="+PREFIX+s["id"],
             "--property=RuntimeMaxSec=1950s","--property=TimeoutStopSec=5s",
             "--property=ExecStopPost=/usr/bin/python3 -B "+str(TERMINAL)+" "+str(slot),
             "--setenv=PYTHONPATH="+str(HARNESS),"/usr/bin/python3","-B",str(slot/"probe.py")]
        result=subprocess.run(cmd,capture_output=True,text=True)
        print(s["id"],"start_exit",result.returncode)
        if result.returncode:raise SystemExit("Admission stopped: launch error, do not replay reserved slot")
        active.add(s["model"])
if __name__=="__main__":main()
