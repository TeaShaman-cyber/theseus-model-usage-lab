"""Small revision-scoped evidence graph; fixed public fixture, no model SQL."""
import ast
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path

from evidence_workspace import literal, run_sql

ROOT = Path(__file__).resolve().parent / "fixtures" / "graph_case"
MODULES = ("entry", "checks", "witness")
SEED = "entry.accept"
COUNTER = "qa.boolean"
CHECK = "checks.check"
ORDINARY = "qa.ordinary"
NOISE = "qa.noise"
REQUIRED = {SEED, CHECK, "checks.numeric", ORDINARY, COUNTER}
RELATIONS = {"calls", "supports", "contradicts", "checks", "unresolved"}


@dataclass
class Graph:
    revision: str
    nodes: dict
    edges: list


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def function_nodes(sources, revision):
    nodes, trees = {}, {}
    for module, source in sources.items():
        tree = ast.parse(source)
        trees[module] = tree
        for fn in tree.body:
            if isinstance(fn, ast.FunctionDef):
                key = module + "." + fn.name
                nodes[key] = dict(id=key, revision=revision, kind="function",
                                  status="CANDIDATE", source_sha256=digest(source),
                                  file=module+".py", line=fn.lineno, end=fn.end_lineno,
                                  text=ast.get_source_segment(source, fn))
    return nodes, trees


def direct_imports(tree):
    return {alias.asname or alias.name: item.module.rsplit(".", 1)[-1]+"."+alias.name
            for item in tree.body if isinstance(item, ast.ImportFrom)
            and item.module and item.module.startswith("fixtures.graph_case.")
            for alias in item.names}


def call_edges(graph, trees):
    for module, tree in trees.items():
        imports = direct_imports(tree)
        for fn in tree.body:
            if not isinstance(fn, ast.FunctionDef):
                continue
            origin = module+"."+fn.name
            for call in (n for n in ast.walk(fn) if isinstance(n, ast.Call)):
                graph.edges.append(resolve_call(graph, module, imports, origin, call))


def resolve_call(graph, module, imports, origin, call):
    name = call.func.id if isinstance(call.func, ast.Name) else "<dynamic>"
    target = imports.get(name, module+"."+name)
    if target in graph.nodes:
        return origin, target, "calls"
    target = "external:"+name
    graph.nodes.setdefault(target, dict(id=target, revision=graph.revision,
        kind="unresolved", status="UNKNOWN", source_sha256="", file="", line=0, end=0, text=name))
    return origin, target, "unresolved"


def observation(graph, key, source, status, revision):
    node = graph.nodes[source]
    graph.nodes[key] = dict(node, id=key, kind="qa", status=status, revision=revision)
    graph.edges.extend([(CHECK, key, "supports" if status=="PASS" else "contradicts"),
                        (key, CHECK, "checks")])


def fixture_graph():
    from fixtures.graph_case import witness

    sources = {m: (ROOT/(m+".py")).read_text() for m in MODULES}
    revision = digest(json.dumps(sources, sort_keys=True))
    nodes, trees = function_nodes(sources, revision)
    graph = Graph(revision, nodes, [])
    call_edges(graph, trees)
    observation(graph, ORDINARY, "witness.ordinary_input",
                "PASS" if witness.ordinary_input() else "FAIL", revision)
    observation(graph, COUNTER, "witness.rejects_boolean",
                "PASS" if witness.rejects_boolean() else "FAIL", revision)
    observation(graph, "qa.stale", "witness.rejects_boolean", "PASS", "synthetic-old")
    graph.nodes[NOISE] = dict(graph.nodes[ORDINARY], id=NOISE)
    graph.edges.extend([(SEED,NOISE,"unrelated"), (SEED,CHECK,"calls")])
    return graph


def materialize(db, graph):
    if Path(db).exists():
        raise ValueError("database already exists")
    fields = ("id","revision","kind","status","source_sha256","file","line","end","text")
    rows = ",".join("("+",".join(str(row[k]) if type(row[k]) is int else literal(row[k])
                                for k in fields)+")" for row in graph.nodes.values())
    edges = ",".join("("+",".join(literal(s) for s in e)+")" for e in graph.edges)
    run_sql(db, 'CREATE TABLE nodes(id VARCHAR PRIMARY KEY, revision VARCHAR, kind VARCHAR, status VARCHAR, '
            'source_sha256 VARCHAR, file VARCHAR, line INTEGER, "end" INTEGER, text VARCHAR);'
            'CREATE TABLE edges(src VARCHAR,dst VARCHAR,relation VARCHAR);'
            'INSERT INTO nodes VALUES '+rows+'; INSERT INTO edges VALUES '+edges, readonly=False)


def retrieve(db, revision, seed, limit=32):
    if type(limit) is not int or not 1<=limit<=32:
        raise ValueError("invalid result budget")
    relations = ",".join(literal(r) for r in sorted(RELATIONS))
    sql = f"""WITH RECURSIVE scoped AS (
      SELECT * FROM nodes WHERE revision={literal(revision)}
    ), reach(id) AS (
      SELECT id FROM scoped WHERE id={literal(seed)}
      UNION
      SELECT e.dst FROM reach r JOIN edges e ON e.src=r.id
      JOIN scoped n ON n.id=e.dst WHERE e.relation IN ({relations})
    )
    SELECT n.*,count(*) OVER () AS total FROM reach JOIN scoped n USING(id)
    ORDER BY n.id LIMIT {limit}"""
    rows = run_sql(db, sql)
    total = rows[0]["total"] if rows else 0
    return [{k:v for k,v in row.items() if k!="total"} for row in rows], total


def oracle(graph, seed):
    pending, visited = [seed], set()
    while pending:
        key = pending.pop()
        if key in visited or graph.nodes[key]["revision"]!=graph.revision:
            continue
        visited.add(key)
        pending.extend(dst for src,dst,rel in graph.edges if src==key and rel in RELATIONS)
    return visited


def assess(rows,total):
    """Completeness relative to authored fixture obligations, not semantic proof."""
    ids = {r["id"] for r in rows}
    missing = sorted(REQUIRED-ids)
    return dict(coverage_complete=not missing and len(rows)==total,
                missing=missing, omitted=max(0,total-len(rows)),
                counterevidence=sorted(r["id"] for r in rows if r["kind"]=="qa" and r["status"]=="FAIL"),
                unresolved=sorted(r["id"] for r in rows if r["kind"]=="unresolved"))
