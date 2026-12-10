"""Authored finite observation economy. No LLM, external retrieval, or actions."""
import hashlib
import json
import random
import sys
from itertools import permutations
from pathlib import Path
from policy import STATES, GOALS, FIXED, table, acquire, choose, fit

COST=(3,1,5,8)
N_TRAIN=48
N_REVEAL=96
def samples(seed,n,p_eligible,p_waived):
    rng=random.Random(seed)
    return [(int(rng.random()<p_eligible),int(rng.random()<p_waived),rng.randrange(1,5),rng.randrange(1,4)) for _ in range(n)]

def independent(goal,s):
    if goal=="units":return s[2]
    if goal=="chargeable":return int(s[0]==1 and s[1]==0)
    return s[2]*s[3] if s[0]==1 and s[1]==0 else 0

def write(path,obj):
    with Path(path).open("x") as f:json.dump(obj,f,indent=2,sort_keys=True);f.write("\n")

def train():
    data=samples(231601,N_TRAIN,0.9,0.8)
    rules={g:fit(g,data,COST,"v1") for g in GOALS}
    write("calibration.json",{"states":data,"full_observation_cost":N_TRAIN*sum(COST),"rules":rules,
        "meaning":"Costs are authored integer observation units. All goals share the same 48 fully observed records; replay evaluates orders offline, not external retrieval."})
    print(json.dumps(rules,sort_keys=True))

def reveal():
    calibration=json.loads(Path("calibration.json").read_text())
    rules=calibration["rules"]
    scenarios=[
      ("recurring",231602,0.9,0.8,COST,"v1"),
      ("hidden_drift",231603,0.1,0.05,COST,"v1"),
      ("declared_change",231604,0.9,0.8,(1,6,5,8),"v2")]
    results=[]
    for name,seed,pe,pw,cost,scope in scenarios:
        states=samples(seed,N_REVEAL,pe,pw)
        for goal in GOALS:
            rows=table(goal)
            order,status=choose(rules[goal],goal,cost,scope)
            cheap=tuple(sorted(FIXED,key=lambda c:(cost[c],c)))
            modes={"all":FIXED,"fixed_stop":FIXED,"cheap_stop":cheap,"learned_guarded":order,
                   "learned_unchecked":tuple(rules[goal]["order"])}
            for mode,o in modes.items():
                total=0;observations=0
                for state in states:
                    r=acquire(rows,state,o,cost,full=mode=="all")
                    assert r["answer"]==independent(goal,state)
                    total+=r["cost"];observations+=len(r["observed"])
                results.append(dict(scenario=name,goal=goal,mode=mode,order=o,
                    admission=status if mode=="learned_guarded" else "FIXED_CONTROL",
                    correct=len(states),cost=total,observations=observations))
    # Exhaustive finite correctness controls across all orders and missing-one-source patterns.
    controls={"cases":0,"correct_answers":0,"justified_abstentions":0}
    for g in GOALS:
        rows=table(g)
        for s in STATES:
            for order in permutations(FIXED):
                for missing in ((),(0,),(1,),(2,),(3,)):
                    r=acquire(rows,s,order,COST,missing)
                    possible={independent(g,h) for h in STATES if all(h[c]==s[c] for c in r["observed"])}
                    assert possible
                    if len(possible)==1:
                        assert r["answer"]==next(iter(possible))
                        controls["correct_answers"]+=1
                    else:
                        assert r["answer"] is None
                        controls["justified_abstentions"]+=1
                    controls["cases"]+=1
    totals={}
    for name,*_ in scenarios:
        totals[name]={m:sum(r["cost"] for r in results if r["scenario"]==name and r["mode"]==m)
                      for m in ("all","fixed_stop","cheap_stop","learned_guarded","learned_unchecked")}
    out={"schema":"finite-observation-economy-v1","calibration_sha256":hashlib.sha256(Path("calibration.json").read_bytes()).hexdigest(),
         "results":results,"aggregate_cost":totals,"controls":controls,
         "calibration_acquisition_cost":calibration["full_observation_cost"],
         "calibration_policy_replays":sum(r["evaluations"] for r in rules.values()),
         "reveal_answer_checks":sum(r["correct"] for r in results)}
    write("results.json",out)
    print(json.dumps({k:v for k,v in out.items() if k!="results"},sort_keys=True))

if __name__=="__main__":
    {"train":train,"reveal":reveal}[sys.argv[1]]()
