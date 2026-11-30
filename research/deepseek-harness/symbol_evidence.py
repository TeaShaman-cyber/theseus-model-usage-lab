"""Conservative direct-call candidate graph for flat Python source snapshots."""
import ast
import hashlib
from pathlib import Path

from evidence_workspace import literal, run_sql


def definitions(path, tree):
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            yield path + ":" + node.name, node
        elif isinstance(node, ast.ClassDef):
            for method in node.body:
                if isinstance(method, ast.FunctionDef):
                    yield path + ":" + node.name + "." + method.name, method


def local_bindings(fn):
    args = fn.args
    names = {a.arg for a in args.posonlyargs + args.args + args.kwonlyargs}
    names.update(a.arg for a in (args.vararg, args.kwarg) if a)
    for n in ast.walk(fn):
        if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)):
            names.add(n.id)
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(n.name)
        elif isinstance(n, ast.alias):
            names.add(n.asname or n.name.split(".")[0])
    return names


def imports(path, tree, nodes):
    candidates = {}
    for n in tree.body:
        if isinstance(n, ast.FunctionDef):
            candidates[n.name] = path + ":" + n.name
        elif isinstance(n, ast.ImportFrom) and n.level == 0 and n.module:
            for a in n.names:
                candidates[a.asname or a.name] = n.module + ".py:" + a.name
    return {k:v for k,v in candidates.items() if v in nodes}


def index(sources):
    trees = {path:ast.parse(code) for path,code in sources.items()}
    funcs = {key:fn for path,tree in trees.items() for key,fn in definitions(path,tree)}
    nodes = {key:{"path":key.split(":")[0],"start":fn.lineno,"end":fn.end_lineno}
             for key,fn in funcs.items()}
    maps = {path:imports(path,tree,nodes) for path,tree in trees.items()}
    edges, unknown = set(), set()
    for key,fn in funcs.items():
        path = nodes[key]["path"]
        add_relations(key,fn,path,maps[path],nodes,edges,unknown)
    return nodes, sorted(edges), sorted(unknown)


def add_relations(key,fn,path,mapping,nodes,edges,unknown):
    shadow = local_bindings(fn)
    for call in (n for n in ast.walk(fn) if isinstance(n,ast.Call)):
        name = ast.unparse(call.func)
        target = mapping.get(name) if isinstance(call.func,ast.Name) and name not in shadow else None
        if not target:
            unknown.add((key,call.lineno,name))
            continue
        edges.add((key,target,"calls"))
        if Path(path).name.startswith("test_") and not Path(nodes[target]["path"]).name.startswith("test_"):
            edges.add((target,key,"tested_by_candidate"))


def select(edges, seeds):
    pending, seen = list(seeds), set()
    while pending:
        node = pending.pop()
        if node not in seen:
            seen.add(node)
            pending.extend(b for a,b,k in edges if a==node and k=="calls")
    return seen | {b for a,b,k in edges if a in seen and k=="tested_by_candidate"}


def sql_select(edges, seeds):
    if not seeds:
        return []
    values = ",".join("("+",".join(literal(s) for s in e)+")" for e in edges)
    sql = "CREATE TABLE edge(src VARCHAR,dst VARCHAR,kind VARCHAR); "
    if values:
        sql += "INSERT INTO edge VALUES "+values+"; "
    seed_sql = "SELECT id FROM (VALUES " + ",".join("("+literal(s)+")" for s in sorted(set(seeds))) + ") AS seed(id)"
    sql += ("WITH RECURSIVE reach(id) AS ("+seed_sql+
            " UNION SELECT dst FROM reach JOIN edge ON src=id AND kind='calls') "
            "SELECT id FROM reach UNION SELECT dst AS id FROM reach JOIN edge ON src=id "
            "AND kind='tested_by_candidate' ORDER BY id")
    return [r["id"] for r in run_sql(":memory:",sql,readonly=False)]


def segment(path, code, start, end):
    return {"path":path,"start":start,"end":end,
            "source_sha256":hashlib.sha256(code.encode()).hexdigest(),
            "text":"".join(code.splitlines(keepends=True)[start-1:end])}


def packet(sources, target, seeds, revision):
    """Freeze a calibration input, not a proof of complete dependency resolution."""
    nodes, edges, unknown = index(sources)
    if not seeds or any(key not in nodes or nodes[key]['path']!=target for key in seeds):
        raise ValueError('invalid target seeds')
    selected = sql_select(edges, seeds)
    if set(selected)!=select(edges,seeds):
        raise ValueError('independent traversal mismatch')
    segments = [segment(target,sources[target],1,len(sources[target].splitlines()))]
    for key in selected:
        row=nodes[key]
        if row['path']!=target:
            segments.append(segment(row['path'],sources[row['path']],row['start'],row['end']))
    return {'revision':revision,'target':target,'seeds':sorted(set(seeds)),
            'symbols':selected,'segments':segments,
            'unresolved':[list(row) for row in unknown if row[0] in selected],
            'completeness':'UNKNOWN',
            'limitations':['Direct call candidates only; dynamic dispatch and global bindings not resolved.',
                           'Test import/call relations are not coverage measurements.',
                           'Dependency excerpts omit module-level context; full target retained.']}
