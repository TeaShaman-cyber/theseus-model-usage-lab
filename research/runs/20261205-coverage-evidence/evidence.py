"""Read verified historical CI artifacts and project source/producer/consumer counts."""
import collections
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT=Path(__file__).resolve().parent
REPO=Path.home()/"work/theseus-session-search-lab"
CASES={
 "a":dict(head="e7331a26746322e8d6bd0ffec93921f8f7a2ec3a",checkout="271775c71ec4c583270e5d745d5a3559cf4cc56f",run=46165172370,artifact=15271601754,digest="0a912f8190a9d049dd3e9619171f0e66063b772ffea4b2eb31576b7146ddaf64"),
 "b":dict(head="c00199a905a3e922c04a8190e43ba576921beeb3",checkout="4b4b9b3362da328114d8598e499235101f4e2aef",run=46168972040,artifact=15272578216,digest="4861ec60826be6ae79b72ede12be85046615642949096841fcd32df245400195"),
}
MEMBERS=("coverage.ini","python.lcov","js.lcov","crap.json")
PATHS=("qa/crap/README.md","qa/crap/run.sh","qa/crap/report.py")
def sha(b):return hashlib.sha256(b).hexdigest()
def git(*a):return subprocess.check_output(["git","-C",str(REPO),*a])
def lcov_paths(text,prefix=""):
    return {prefix+s[3:] for s in text.splitlines() if s.startswith("SF:")}
def key(path):
    if path.endswith(".py") and path.startswith(("session_search/","scripts/")):
        return ("python",path.split("/")[0])
    if path.endswith(".mjs") and path.startswith("functions/"):
        return ("typescript","functions/tests" if path.startswith("functions/tests/") else "functions")
    raise ValueError(f"unclassified source path: {path}")
def summarize(tree,py,js,report):
    measured=lcov_paths(py)|lcov_paths(js,"functions/")
    report_paths={r["path"] for r in report}
    if not (measured|report_paths)<=tree:
        raise ValueError("coverage/report path not in tracked tree")
    rows={}
    for path in sorted(tree):
        language,root=key(path)
        row=rows.setdefault((language,root),dict(language=language,root=root,tracked_source_files=0,lcov_files=0,report_files=0,report_units=0,unknown_units=0))
        row["tracked_source_files"]+=1
        row["lcov_files"]+=int(path in measured)
        row["report_files"]+=int(path in report_paths)
    for r in report:
        k=key(r["path"])
        if k[0]!=r["language"]:raise ValueError("language mismatch")
        rows[k]["report_units"]+=1
        rows[k]["unknown_units"]+=int(r["crap"] is None)
    return [rows[k] for k in sorted(rows)]
def source_tree(rev):
    raw=git("ls-tree","-r","--name-only",rev,"session_search","scripts","functions")
    tree=set()
    for path in raw.decode().splitlines():
        try:key(path)
        except ValueError:continue
        tree.add(path)
    return tree
def project(case,raw):
    c=CASES[case]
    assert set(raw)==set(MEMBERS)
    assert c["head"] in git("show","-s","--format=%P",c["checkout"]).decode().split()
    assert not git("diff","--name-only",c["head"],c["checkout"],"--","qa/crap","session_search","scripts","functions","requirements-dev.txt")
    tree=source_tree(c["checkout"])
    assert tree==source_tree(c["head"])
    d=json.loads(raw["crap.json"])
    assert d["source_sha"]==c["checkout"] and d["schema"]=="session-search-crap-v1"
    rows=summarize(tree,raw["python.lcov"].decode(),raw["js.lcov"].decode(),d["rows"])
    for lang in ("python","typescript"):
        assert sum(r["report_units"] for r in rows if r["language"]==lang)==d["summary"][lang]["units"]
        assert sum(r["unknown_units"] for r in rows if r["language"]==lang)==d["summary"][lang]["unknown"]
    return dict(**c,source_revision=c["head"],source_sha256={p:sha(git("show",c["head"]+":"+p)) for p in PATHS},
                member_sha256={p:sha(b) for p,b in raw.items()},coverage_ini=raw["coverage.ini"].decode(),
                schema=d["schema"],rows=rows)
def extract(case,archive):
    c=CASES[case]
    assert sha(Path(archive).read_bytes())==c["digest"]
    with zipfile.ZipFile(archive) as z:
        assert all(z.getinfo(p).file_size<2_000_000 for p in MEMBERS)
        raw={p:z.read(p) for p in MEMBERS}
    result=project(case,raw)
    dest=ROOT/"artifacts"/case
    dest.mkdir(parents=True,exist_ok=False)
    for p,b in raw.items():
        (dest/(p+".gz")).write_bytes(gzip.compress(b,mtime=0))
    (ROOT/f"evidence-{case}.json").write_text(json.dumps(result,indent=2)+"\n")
    print(case,json.dumps(result["rows"]))
def replay():
    for case in CASES:
        raw={p:gzip.decompress((ROOT/"artifacts"/case/(p+".gz")).read_bytes()) for p in MEMBERS}
        result=project(case,raw)
        assert result==json.loads((ROOT/f"evidence-{case}.json").read_text())
        print(case,"projection and member hashes PASS")
if __name__=="__main__":
    if len(sys.argv)==1:replay()
    else:extract(*sys.argv[1:])
