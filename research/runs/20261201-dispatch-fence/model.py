"""Finite two-worker admission model; abstract storage crash, not an fs proof."""
from collections import deque
import json
import subprocess

# marker: absent, volatile, durable; workers: ready, owner, consumed, dead.
INITIAL = ("absent", "ready", "ready", 0)


def worker_events(marker, phase, count, policy):
    if phase == "ready" and (marker == "absent" or policy == "nonexclusive"):
        yield "reserve", "volatile", "owner", count
    if phase == "owner" and marker == "volatile":
        yield "sync", "durable", phase, count
    if phase == "owner" and (marker == "durable" or policy == "send_before_sync"):
        yield "send", marker, "consumed", count + 1
    if phase in ("owner", "consumed"):
        yield "crash", marker, "dead", count
    if phase == "dead":
        yield "restart", marker, "ready", count


def successors(state, policy):
    marker, a, b, count = state
    if count >= 2:
        return
    for event, m, p, n in worker_events(marker, a, count, policy):
        yield "A:" + event, (m, p, b, n)
    for event, m, p, n in worker_events(marker, b, count, policy):
        yield "B:" + event, (m, a, p, n)
    if marker == "volatile":
        yield "storage-crash", ("absent", "dead", "dead", count)
    if policy == "rearm" and marker == "durable":
        yield "delete-marker", ("absent", a, b, count)


def explore(policy):
    paths = {INITIAL: []}
    queue = deque([INITIAL])
    edges = set()
    while queue:
        state = queue.popleft()
        for event, target in successors(state, policy):
            edges.add((state, target))
            if target not in paths:
                paths[target] = paths[state] + [event]
                queue.append(target)
    return paths, edges


def sql_reachable(edges):
    # All vertex labels are generated from the finite model, not input.
    def label(state):
        return ":".join(map(str,state))
    values = ",".join("('" + label(a) + "','" + label(b) + "')" for a,b in sorted(edges))
    query = f"""WITH RECURSIVE edge(src,dst) AS (VALUES {values}),
    reach(state) AS (SELECT '{label(INITIAL)}' UNION
    SELECT edge.dst FROM reach JOIN edge ON reach.state=edge.src)
    SELECT state FROM reach ORDER BY state;"""
    rows = json.loads(subprocess.check_output(
        ["/usr/local/bin/duckdb","-batch","-bail","-json"],input=query,text=True))
    return {row["state"] for row in rows}


def report(policy):
    paths, edges = explore(policy)
    if sql_reachable(edges) != {":".join(map(str,s)) for s in paths}:
        raise ValueError("relational reachability mismatch")
    violations = [path for state,path in paths.items() if state[-1] > 1]
    return {"states":len(paths),"edges":len(edges),
            "shortest_violation":min(violations,key=len,default=None)}


def verify():
    result = {policy:report(policy) for policy in
              ("candidate","nonexclusive","send_before_sync","rearm")}
    if result["candidate"]["shortest_violation"] is not None:
        raise ValueError("candidate violation")
    if any(v["shortest_violation"] is None for k,v in result.items() if k != "candidate"):
        raise ValueError("negative control escaped")
    return result


if __name__ == "__main__":
    print(json.dumps(verify(),indent=2,sort_keys=True))
