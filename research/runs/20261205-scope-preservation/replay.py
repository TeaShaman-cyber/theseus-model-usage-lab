"""Replay the two historical scope witnesses on trusted project-owned Git sources."""
import json, tempfile, pathlib, subprocess, os, re, sys, runpy
repo=pathlib.Path.home()/"work/theseus-session-search-lab"
def git(*a): return subprocess.check_output(["git","-C",str(repo),*a])
def source(rev,path): return git("show",f"{rev}:{path}")
def run(cmd,root,**kw): return subprocess.run(cmd,cwd=root,text=True,capture_output=True,**kw)
def put(root,path,b):
    p=root/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);return p
def summary(sha,find,stamp):
    return {"user":{"login":"chatgpt-codex-connector[bot]"},"updated_at":stamp,"body":"<!-- codex-pull-request-review-summary -->\n<!-- codex-review-state:v1 "+json.dumps({"code_review":{"commit_sha":sha,"has_any_findings":find,"has_unresolved_findings":find,"status":"completed"}})+" -->\n## Codex Review Summary"}
def pagination(e):
    head="a"*40
    pages=[[summary("b"*40,False,"2026-10-24T19:00:00Z")]+[{"user":{"login":"human"},"body":"ordinary"}]*99,[summary(head,True,"2026-10-24T21:00:00Z")]]
    rows=[]
    for r in (e["old_revision"],e["new_revision"]):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d);subprocess.run(["git","init","-q",d],check=True)
            for p in ("scripts/codex_review_status.py","tools/pr/codex-review-status.sh"):put(root,p,source(r,p))
            fake=put(root,"fake-gh",b'#!/usr/bin/env python3\n'+("import sys,json\na=sys.argv[1:]\nif a[0]=='repo': print('test/fixture')\nelif a[0]=='pr': print("+repr(head)+")\nelif a[0]=='api':\n p="+repr(pages)+"\n print(json.dumps(p if '--paginate' in a and '--slurp' in a else p[0]))\nelse: sys.exit(2)\n").encode())
            fake.chmod(0o755)
            out=run(["sh","tools/pr/codex-review-status.sh","1"],root,env={**os.environ,"GH_BIN":str(fake)})
            assert out.returncode==0,out.stderr
            rows.append(json.loads(out.stdout)["status"])
    assert rows==[e["old_status"],e["new_status"]],rows
    return rows
def map_witness(e):
    workflow=source(e["old_revision"],".github/workflows/repository-map.yml").decode()
    match=re.search(r"for path in \\\n.*?\n\s*done",workflow,re.S)
    assert match
    with tempfile.TemporaryDirectory() as d:
        root=pathlib.Path(d);module=put(root,"verify_repository_map.py",source(e["new_revision"],"scripts/verify_repository_map.py"))
        required=runpy.run_path(str(module))["REQUIRED_PATHS"]
        paths=[x+"core.mjs" if x.endswith("/") else x for x in required]
        assert len(paths)==e["required_paths"]
        mapdir=root/"repository-map";(mapdir/"map").mkdir(parents=True)
        (mapdir/"MAP.md").write_text("Compact summary\n")
        (mapdir/"map/detail.md").write_text("\n".join(paths))
        machine=mapdir/"map.json"
        machine.write_text(json.dumps({"files":[{"path":x,"error":None} for x in paths]}))
        a=run(["sh","-ec",match.group(0)],root)
        b=run([sys.executable,str(module),str(mapdir)],root)
        machine.write_text(json.dumps({"files":[{"path":x,"error":None} for x in paths[:-1]]}))
        c=run([sys.executable,str(module),str(mapdir)],root)
        assert [a.returncode,b.returncode,c.returncode]==[e["complete_paginated_old_exit"],e["complete_paginated_new_exit"],e["missing_required_path_new_exit"]]
        assert "MAP_PATH_MISSING" in c.stderr
        return [a.returncode,b.returncode,c.returncode]
if __name__=="__main__":
    e=json.loads(pathlib.Path(__file__).with_name("evidence.json").read_text())
    print(json.dumps({"pagination":pagination(e["pagination"]),"map":map_witness(e["map"])}))
