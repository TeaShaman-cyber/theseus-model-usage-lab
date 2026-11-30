"""Replay a frozen public PR case. Run from the trusted downloaded data directory.

No inference, no network, no private data. Source import edges are candidates.
"""
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from evidence_workspace import literal, run_sql

HEAD = "0958a0429c54415173c59344ba7c8eb26d0eff52"
FIX = "47f13b44d6e50dddc81d092ad1802894b4ee3f08"
SEED = "verify_budget.py"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def imported(node):
    if isinstance(node, ast.Import):
        return [a.name for a in node.names]
    if isinstance(node, ast.ImportFrom) and not node.level and node.module:
        return [node.module]
    return []


def import_edges(sources):
    edges = set()
    for path, code in sources.items():
        for node in ast.walk(ast.parse(code)):
            for name in imported(node):
                dst = name + ".py"
                if dst not in sources:
                    continue
                edges.add((path, dst, "imports"))
                if path.startswith("test_"):
                    edges.add((dst, path, "tested_by_candidate"))
    return sorted(edges)


def closure(edges, seed):
    pending, seen = [seed], set()
    while pending:
        node = pending.pop()
        if node not in seen:
            seen.add(node)
            pending.extend(b for a, b, _ in edges if a == node)
    return seen


def sql_closure(edges, seed):
    values = ",".join("(" + ",".join(literal(s) for s in e) + ")" for e in edges)
    sql = ("SET enable_external_access=false; SET lock_configuration=true; "
           "CREATE TABLE edge(src VARCHAR,dst VARCHAR,kind VARCHAR); INSERT INTO edge VALUES "
           + values + "; WITH RECURSIVE reach(id) AS (SELECT " + literal(seed)
           + " UNION SELECT dst FROM reach JOIN edge ON src=id) SELECT id FROM reach ORDER BY id")
    return [r["id"] for r in run_sql(":memory:", sql, readonly=False)]


def observed_scope(scopes, path, line):
    for scope in scopes:
        file, sep, window = scope.partition(":")
        if file != path:
            continue
        if not sep:
            return True
        start, end = map(int, window.split("-"))
        if start <= line <= end:
            return True
    return False


WITNESS = """
import json,pathlib,tempfile,shutil
from verify_budget import verify
r=pathlib.Path('../runs').resolve()
with tempfile.TemporaryDirectory() as t:
    dst=pathlib.Path(t)/'budget'
    shutil.copytree(r/'20261129-openrca-budget',dst)
    trace=r/'20261129-openrca-trace';metric=r/'20261129-openrca-telecom'
    original=verify(dst,trace,metric)
    p=dst/'2020_05_31.json';d=json.loads(p.read_text())
    a=next(x for x in d['rows'] if x['row_id']==47)['arms']['retrospective']['M']['budget_curve']['1024']
    assert a['cards']==2
    a['cards']=2.5
    p.write_text(json.dumps(d))
    try:
        result=verify(dst,trace,metric)
    except AssertionError:
        print(json.dumps({'status':'REJECTED'}))
    else:
        print(json.dumps({'status':'ACCEPTED','original':original['groups']['all']['retrospective']['M']['1024']['cards'],'changed':result['groups']['all']['retrospective']['M']['1024']['cards']}))
"""


def witness(revision):
    return json.loads(subprocess.check_output([sys.executable, "-B", "-c", WITNESS],
                      cwd=Path(revision)/"research/openrca", text=True))


def qa_scope():
    directory, = Path("qa").glob("combined.*")
    raw = (directory/"crap.json").read_bytes()
    report = json.loads(raw)
    if report["sourceCommit"] != HEAD:
        raise ValueError("quality source revision mismatch")
    path = "research/openrca/verify_budget.py"
    lcov = (directory/"lcov.info").read_text()
    return {"source_commit": report["sourceCommit"], "crap_sha256": sha(raw),
            "reported_files": len(report["files"]), "target_crap": "UNKNOWN",
            "target_in_crap_files": path in report["files"],
            "target_in_lcov": any(x == "SF:"+path for x in lcov.splitlines()),
            "lcov_sha256": sha(lcov.encode())}


def mutation_scope():
    output = []
    for directory in ("mutation", "mutation-ledger-postgres", "mutation-source-batch-pooled"):
        file, = Path(directory).glob("*.json")
        raw = file.read_bytes()
        row = json.loads(raw)
        output.append({"sha256": sha(raw), "receipt": row,
                       "covers_review_line": observed_scope(row["scope"],
                                       "src/dreaming/source-batch-postgres.ts", 440)})
    return output


def main():
    directory = Path(HEAD)/"research/openrca"
    sources = {p.name:p.read_text() for p in sorted(directory.glob("*.py"))}
    edges = import_edges(sources)
    reachable = sql_closure(edges, SEED)
    if set(reachable) != closure(edges, SEED):
        raise ValueError("independent traversal mismatch")
    before, after = witness(HEAD), witness(FIX)
    if before != {"status":"ACCEPTED","original":102,"changed":102.5} or after != {"status":"REJECTED"}:
        raise ValueError("witness mismatch")
    # Gold stays separate from the model-input manifest; do not send this receipt to reviewer.
    print(json.dumps({"head":HEAD,"fix":FIX,"source_files":{p:sha(s.encode()) for p,s in sources.items()},
                      "edges":edges,"reachable":reachable,"seed":SEED,
                      "graph_scope":"file import and reverse test-import candidates only",
                      "witness_before":before,"witness_after":after,
                      "qa":qa_scope(),"mutation":mutation_scope()}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
