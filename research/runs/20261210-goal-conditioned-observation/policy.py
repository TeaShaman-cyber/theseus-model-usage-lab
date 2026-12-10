"""Finite conditional sufficiency, independent of economic ordering."""
from itertools import product, permutations
from observation_value import assess

STATES=tuple(product((0,1),(0,1),(1,2,3,4),(1,2,3)))
FIXED=(0,1,2,3)
GOALS=("fee","units","chargeable")

def target(goal,s):
    e,w,n,r=s
    if goal=="fee":return e*(1-w)*n*r
    if goal=="units":return n
    if goal=="chargeable":return e*(1-w)
    raise ValueError("unqualified goal")

def table(goal):
    return tuple((i,target(goal,s),s) for i,s in enumerate(STATES))

def acquire(rows,state,order,cost,missing=(),full=False):
    if tuple(sorted(order))!=FIXED or len(cost)!=4 or any(type(c) is not int or c<=0 for c in cost):
        raise ValueError("invalid order or cost")
    # Completeness relative to the explicit, finite declared domain, not the world.
    if tuple((i,s) for i,_,s in rows)!=tuple(enumerate(STATES)):
        return dict(answer=None,attempted=[],observed=[],cost=0,status="INCOMPLETE_DOMAIN")
    if state not in STATES:raise ValueError("outside declared domain")
    remaining=rows
    attempted=[];observed=[];total=0
    for col in order:
        if not full and assess(remaining,()).status=="ALREADY_UNIFORM":break
        attempted.append(col);total+=cost[col]
        if col in missing:continue
        observed.append(col)
        remaining=tuple(row for row in remaining if row[2][col]==state[col])
    report=assess(remaining,())
    answer=remaining[0][1] if report.status=="ALREADY_UNIFORM" else None
    return dict(answer=answer,attempted=attempted,observed=observed,cost=total,status=report.status)

def fit(goal,samples,cost,scope):
    rows=table(goal)
    orders=tuple(permutations(FIXED))
    totals=[sum(acquire(rows,s,o,cost)["cost"] for s in samples) for o in orders]
    index=min(range(len(orders)),key=lambda i:(totals[i],orders[i]))
    return dict(goal=goal,scope=scope,cost=list(cost),order=list(orders[index]),samples=len(samples),
                training_cost=totals[index],evaluations=len(samples)*len(orders))

def choose(rule,goal,cost,scope):
    if rule["goal"]==goal and rule["scope"]==scope and rule["cost"]==list(cost):
        return tuple(rule["order"]),"CANDIDATE"
    return FIXED,"UNKNOWN"
