"""Project producer facts from pinned git tree and generated map; no review verdict."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

PATH_TOKEN=re.compile(r"(?<![A-Za-z0-9_.\-/])[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)+/?(?![A-Za-z0-9_.\-/])")
def project(text,tree,files,root,details):
    rows=[]
    for literal in sorted(set(PATH_TOKEN.findall(text))):
        path=literal.rstrip("/")
        kind=tree.get(path)
        if kind is None: continue
        if kind=="040000 tree":
            matched=[f for f in files if f["path"].startswith(path+"/")]
        else:
            matched=[f for f in files if f["path"]==path]
        rows.append(dict(literal=literal,git_type=kind,map_rows=len(matched),
            parsed_rows=sum(f["error"] is None for f in matched),
            root_literal=literal in root,
            detail_pages=sorted(k for k,v in details.items() if literal in v)))
    return rows

def sha(b):return hashlib.sha256(b).hexdigest()

def extract(repo,output):
    repo=Path(repo);artifact=repo/".dekko"
    raw=subprocess.check_output(["git","-C",str(repo),"ls-tree","-rtz","HEAD"])
    tree={}
    for record in raw.decode().split("\0"):
        if not record:continue
        meta,path=record.split("\t",1);mode,kind,_=meta.split()
        tree[path]=mode+" "+kind
    rev=subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD"],text=True).strip()
    workflow=".github/workflows/repository-map.yml"
    verifier="scripts/verify_repository_map.py"
    paths=[workflow]+([verifier] if verifier in tree else [])
    sources={p:subprocess.check_output(["git","-C",str(repo),"show","HEAD:"+p]) for p in paths}
    text="\n".join(b.decode() for b in sources.values())
    mapraw=(artifact/"map.json").read_bytes()
    data=json.loads(mapraw)
    assert data["version"]==11,data["version"]
    rootraw=(artifact/"MAP.md").read_bytes()
    detailraw={str(p.relative_to(artifact)):p.read_bytes() for p in sorted((artifact/"map").rglob("*.md"))}
    rows=project(text,tree,data["files"],rootraw.decode(),{k:v.decode() for k,v in detailraw.items()})
    result=dict(source_revision=rev,generator=data["generator"],schema_version=data["version"],generator_version="1.9.0",
        source_sha256={k:sha(v) for k,v in sources.items()},git_tree_listing_sha256=sha(raw),
        artifact_sha256={"map.json":sha(mapraw),"MAP.md":sha(rootraw),**{k:sha(v) for k,v in detailraw.items()}},
        map_rows=len(data["files"]),parsed_rows=sum(f["error"] is None for f in data["files"]),
        detail_page_count=len(detailraw),rows=rows)
    Path(output).write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k not in ("artifact_sha256","git_tree_listing_sha256","source_sha256")},indent=2))

if __name__=="__main__":extract(sys.argv[1],sys.argv[2])
