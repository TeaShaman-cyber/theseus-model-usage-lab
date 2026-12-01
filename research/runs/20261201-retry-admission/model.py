"""Finite admission exploration, independent policy checks in DuckDB."""
from collections import deque
from itertools import product
import json
import subprocess

from admission import decision

PHASES = ("READY", "NOT_SENT", "AMBIGUOUS", "RESPONSE_OBSERVED", "UNKNOWN")
INITIAL = ("READY", 0, 0, 1)


def successors(state, policy):
    phase, starts, sends, remaining = state
    if remaining:
        yield "clock-expires", (phase, starts, sends, 0)
    if policy(phase, starts, remaining):
        yield "reserve", ("CONNECTING", starts + 1, sends, remaining)
    if phase == "CONNECTING":
        yield "connect-refused", ("NOT_SENT", starts, sends, remaining)
        yield "connect-other-failure", ("UNKNOWN", starts, sends, remaining)
        yield "connect-ok", ("CONNECTED", starts, sends, remaining)
    if phase == "CONNECTED" and remaining:
        yield "dispatch", ("DISPATCHED", starts, sends + 1, remaining)
    if phase == "DISPATCHED":
        yield "lost-response", ("AMBIGUOUS", starts, sends, remaining)
        yield "headers-received", ("RESPONSE_OBSERVED", starts, sends, remaining)


def explore(policy):
    queue = deque([INITIAL])
    paths = {INITIAL: []}
    edges = set()
    while queue:
        state = queue.popleft()
        for event, target in successors(state, policy):
            edges.add((state, event, target))
            if target not in paths:
                paths[target] = paths[state] + [event]
                queue.append(target)
    return paths, edges


def invalid(state):
    _, starts, sends, _ = state
    return starts > 2 or sends > 1


def report(policy):
    paths, edges = explore(policy)
    bad = [path for state, path in paths.items() if invalid(state)]
    late_reserves = [paths[src] + [event] for src, event, _ in edges
                     if event == "reserve" and not src[3]]
    return {"states": len(paths), "edges": len(edges),
            "shortest_violation": min(bad + late_reserves, key=len, default=None)}


def sql_truth_table():
    query = """
    SELECT phase,starts,remaining,
      CASE WHEN phase IN ('READY','NOT_SENT') AND starts BETWEEN 0 AND 1
        AND remaining > 0 THEN true ELSE false END AS allowed
    FROM (VALUES ('READY'),('NOT_SENT'),('AMBIGUOUS'),('RESPONSE_OBSERVED'),('UNKNOWN')) p(phase)
    CROSS JOIN range(0,4) s(starts)
    CROSS JOIN (VALUES (-1),(0),(1)) r(remaining)
    ORDER BY phase,starts,remaining
    """
    return json.loads(subprocess.check_output(
        ["/usr/local/bin/duckdb", "-json", "-c", query], text=True))


def verify():
    rows = [dict(phase=p, starts=s, remaining=r, allowed=decision(p,s,r))
            for p,s,r in product(sorted(PHASES), range(4), (-1,0,1))]
    if rows != sql_truth_table():
        raise ValueError("SQL admission disagreement")
    variants = {
        "candidate": decision,
        "retry_unknown": lambda p,s,r: (decision(p,s,r) or
                                         (p=="AMBIGUOUS" and s<2 and r>0)),
        "renew_budget": lambda p,s,r: decision(p,s,1),
        "extra_start": lambda p,s,r: p in ("READY","NOT_SENT") and s<3 and r>0,
    }
    result = {name: report(policy) for name,policy in variants.items()}
    if result["candidate"]["shortest_violation"] is not None:
        raise ValueError("candidate unsafe")
    if any(v["shortest_violation"] is None for k,v in result.items() if k!="candidate"):
        raise ValueError("negative control escaped")
    return {"truth_rows":len(rows),"admitted":sum(r["allowed"] for r in rows),
            "variants":result}


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2, sort_keys=True))
