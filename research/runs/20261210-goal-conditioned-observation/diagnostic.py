"""Post-reveal structural baseline; not a new held-out panel."""
import json
from pathlib import Path
from experiment import samples, COST, N_REVEAL, independent
from policy import GOALS, table, acquire
scenarios=[
 ("recurring",231602,0.9,0.8,COST),
 ("hidden_drift",231603,0.1,0.05,COST),
 ("declared_change",231604,0.9,0.8,(1,6,5,8))]
out=[]
for name,seed,pe,pw,cost in scenarios:
 states=samples(seed,N_REVEAL,pe,pw)
 for goal in GOALS:
  if goal=="units":
   order=(2,0,1,3)
  else:
   order=tuple(sorted((0,1),key=lambda c:(cost[c],c)))+tuple(sorted((2,3),key=lambda c:(cost[c],c)))
  rows=table(goal)
  result=[acquire(rows,s,order,cost) for s in states]
  assert all(r["answer"]==independent(goal,s) for r,s in zip(result,states))
  out.append(dict(scenario=name,goal=goal,order=order,cost=sum(r["cost"] for r in result),correct=len(result)))
aggregate={name:sum(r["cost"] for r in out if r["scenario"]==name) for name,*_ in scenarios}
with Path('diagnostic.json').open('x') as f:json.dump(dict(status="POST_REVEAL",rows=out,aggregate=aggregate),f,indent=2);f.write("\n")
print(json.dumps(aggregate))
