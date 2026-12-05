"""Finite relation witnesses for known source/consumer boundaries, not defect verdicts."""
import ast
import configparser
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parent
COVER=ROOT.parent/"20261205-coverage-evidence"
MAP=ROOT.parent/"20261205-producer-evidence"
spec=importlib.util.spec_from_file_location("coverage_evidence",COVER/"evidence.py")
cover=importlib.util.module_from_spec(spec);spec.loader.exec_module(cover)
def sha(b):return hashlib.sha256(b).hexdigest()

def compare(p,c,e,u):
    p,c,e,u=map(set,(p,c,e,u))
    if not (e|u)<=p or e&u:raise ValueError("invalid exclusion or unknown domain")
    eligible=p-e-u
    return dict(matched=sorted(eligible&c),missing=sorted(eligible-c),excluded=sorted(e),
        unknown=sorted(u),unexpected=sorted(c-p),excluded_but_present=sorted(e&c),
        unknown_but_present=sorted(u&c))

def python_obligation(source):
    try:
        tree=ast.parse(source)
    except (SyntaxError,ValueError,UnicodeError):return "unknown",None
    n=sum(isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef)) for x in ast.walk(tree))
    return ("candidate" if n else "excluded"),n

def coverage_case(case):
    raw={p:gzip.decompress((COVER/"artifacts"/case/(p+".gz")).read_bytes()) for p in cover.MEMBERS}
    prior=cover.project(case,raw)
    assert prior==json.loads((COVER/f"evidence-{case}.json").read_text())
    rev=prior["source_revision"]
    ini=configparser.ConfigParser();ini.read_string(prior["coverage_ini"])
    roots=[x.strip() for x in ini["run"]["source"].split(",")]
    assert roots and all(re.fullmatch(r"[a-zA-Z0-9_]+",x) for x in roots)
    tracked=cover.git("ls-tree","-r","--name-only",rev,*roots).decode().splitlines()
    p={x for x in tracked if x.endswith(".py")}
    measured=cover.lcov_paths(raw["python.lcov"].decode())
    c={r["path"] for r in json.loads(raw["crap.json"])["rows"] if r["language"]=="python"}
    rows={}
    for path in sorted(p):
        blob=cover.git("show",rev+":"+path)
        status,n=python_obligation(blob)
        rows[path]={"status":status,"ast_function_defs":n,"source_sha256":sha(blob),
                    "lcov_present":path in measured,"report_present":path in c}
    e={x for x,v in rows.items() if v["status"]=="excluded"}
    u={x for x,v in rows.items() if v["status"]=="unknown"}
    return dict(source_revision=rev,source_scope="tracked Python files under coverage.ini source roots",
                comparison_unit="file with at least one AST function definition; not per-function equivalence to Crapper",
                exclusion="zero FunctionDef/AsyncFunctionDef nodes",unknown_rule="AST cannot parse",
                producer_artifact_sha256=prior["member_sha256"],roots=roots,
                relation=compare(p,c,e,u),lcov_relation=compare(p,measured,set(),set()),rows=rows)

def map_case(case):
    raw=(MAP/f"evidence-{case}.json").read_bytes()
    d=json.loads(raw);rev=d["source_revision"]
    if case=="a":
        source=cover.git("show",rev+":.github/workflows/repository-map.yml")
        assert sha(source)==d["source_sha256"][".github/workflows/repository-map.yml"]
        match=re.search(r"for path in \\\n(.*?)\n\s*do\n\s*grep -Fq",source.decode(),re.S)
        assert match
        paths=[x.strip().removesuffix("\\").strip() for x in match.group(1).splitlines()]
    else:
        source=cover.git("show",rev+":scripts/verify_repository_map.py")
        assert sha(source)==d["source_sha256"]["scripts/verify_repository_map.py"]
        tree=ast.parse(source)
        node=next(x for x in tree.body if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="REQUIRED_PATHS" for t in x.targets))
        paths=list(ast.literal_eval(node.value))
    assert len(paths)==len(set(paths)) and all(paths)
    p=set(paths);rows={r["literal"]:r for r in d["rows"] if r["literal"] in p}
    assert set(rows)==p
    parsed={x for x,r in rows.items() if r["parsed_rows"]>0}
    root={x for x,r in rows.items() if r["root_literal"]}
    combined=root|{x for x,r in rows.items() if r["detail_pages"]}
    return dict(source_revision=rev,projection_sha256=sha(raw),comparison_unit="declared required path literal",
                parsed_presence=compare(p,parsed,set(),set()),
                root_navigation=compare(p,root,set(),set()),combined_navigation=compare(p,combined,set(),set()),
                observed_rows=rows,limit="uses previously replayed neutral projection; literal navigation only, not parsed membership or all repo paths")

def main():
    for case in "ab":
        for family,fn in (("coverage",coverage_case),("map",map_case)):
            result=fn(case)
            dest=ROOT/f"{family}-{case}.json"
            content=json.dumps(result,indent=2,sort_keys=True)+"\n"
            if dest.exists():assert dest.read_text()==content
            else:dest.write_text(content)
            r=result["relation"] if family=="coverage" else result["root_navigation"]
            print(family,case,{k:len(v) for k,v in r.items()})
            if family=="map":print("combined",len(result["combined_navigation"]["missing"]),"parsed",len(result["parsed_presence"]["missing"]))
if __name__=="__main__":main()
