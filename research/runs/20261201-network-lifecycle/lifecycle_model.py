"""Finite abstraction of the observed relay cleanup path; not a full CFG proof."""
from collections import deque
from itertools import product
import json
import subprocess


def graph(policy):
    edges = [("start", "dispatched", "send")]
    for owner, drained, fault in product(("attached", "detached"), (0, 1), (0, 1)):
        headers = f"headers/{owner}"
        done = f"done/{owner}/{drained}"
        final = f"final/{owner}/{drained}/{fault}"
        edges.extend([
            ("dispatched", headers, "getresponse"),
            (headers, done, "done+drain" if drained else "done-before-http-end"),
            (done, final, "recorder-fault" if fault else "recorder-ok"),
        ])
        conn_open = policy == "original" and fault and owner == "attached"
        resp_open = policy == "original" and not drained and (fault or owner == "detached")
        terminal = f"exit/{int(bool(conn_open))}/{int(bool(resp_open))}"
        edges.append((final, terminal, "unwind"))
    return sorted(set(edges))


def bfs(edges):
    adjacent = {}
    for src, dst, label in edges:
        adjacent.setdefault(src, []).append((dst, label))
    paths = {"start": []}
    queue = deque(["start"])
    while queue:
        src = queue.popleft()
        for dst, label in adjacent.get(src, []):
            if dst not in paths:
                paths[dst] = paths[src] + [(src, label, dst)]
                queue.append(dst)
    return paths


def sql_distances(edges):
    # Independent recursive relational reachability on the same extracted graph.
    values = ",".join("('" + "','".join(edge[:2]) + "')" for edge in edges)
    sql = f"""
    WITH RECURSIVE edge(src,dst) AS (VALUES {values}),
    reach(state,depth) AS (
        SELECT 'start',0 UNION
        SELECT edge.dst,reach.depth+1 FROM reach JOIN edge ON reach.state=edge.src
        WHERE reach.depth<12
    )
    SELECT state,min(depth) AS depth FROM reach GROUP BY state ORDER BY state;
    """
    raw = subprocess.check_output(["duckdb", "-json", "-c", sql], text=True)
    return {row["state"]: row["depth"] for row in json.loads(raw)}


def model_receipt():
    report = {}
    for policy in ("original", "owned"):
        edges = graph(policy)
        paths = bfs(edges)
        if sql_distances(edges) != {node: len(path) for node, path in paths.items()}:
            raise RuntimeError("reachability mismatch")
        violations = {node: path for node, path in paths.items()
                      if node.startswith("exit/") and node != "exit/0/0"}
        report[policy] = {"states": len(paths), "edges": len(edges),
                          "shortest_counterexamples": violations}
    if not report["original"]["shortest_counterexamples"] or report["owned"]["shortest_counterexamples"]:
        raise RuntimeError("unexpected invariant result")
    return report


if __name__ == "__main__":
    print(json.dumps(model_receipt(), indent=2))
