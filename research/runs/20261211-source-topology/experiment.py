"""Counterfactual grouping stress test over previously verified frozen ranks."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from neighborhood import direct, expand, measure
from topology import partition, rebind, diversified

REF="393d14c1e5a260abb511e0925cc474e27f4b77de"
PREFIX="experiments/019-cli-semantic-sidecar/"
def sha(b):return hashlib.sha256(b).hexdigest()
def wire(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()
def main(repo):
    def get(p):
        return subprocess.check_output(["git","-C",repo,"show",REF+":"+PREFIX+p])
    for line in get("result/SHA256SUMS").decode().splitlines():
        h,p=line.split(maxsplit=1)
        assert sha(get("result/"+p))==h
    ns={}
    exec(compile(get("cli_fixture.py"),"pinned-fictional-fixture","exec"),ns)
    fixture=ns["fixture"]()
    old=json.loads(get("result/result.json"))
    assert old["source_sha"]==sha(wire(fixture))
    prior_path=Path("../20261210-source-neighborhood/results.json")
    prior=json.loads(prior_path.read_text())
    assert prior["source_commit"]==REF and prior["source_sha"]==old["source_sha"] and prior["vectors_sha"]==old["vectors_sha"]==sha(get("result/vectors.json.gz"))
    sessions={s["id"]:{m["id"]:m["text"] for m in s["messages"]} for s in fixture["sessions"]}
    texts={i:t for s in sessions.values() for i,t in s.items()}
    assert len(texts)==39
    result=[]
    for kind in ("original","split","rotated","singleton"):
        current=partition(sessions,kind)
        assert {i:t for s in current.values() for i,t in s.items()}==texts
        assert sum(map(len,current.values()))==len(texts)
        source={i:sid for sid,s in current.items() for i in s}
        for q,row,prev in zip(fixture["queries"],old["rows"],prior["results"],strict=True):
            assert q["id"]==row["query"]==prev["query"] and q["gold"]==row["gold"]==prev["gold"]
            dense=rebind(row["arms"]["semantic"],current)
            assert direct(dense) and set(direct(dense))==set(prev["arms"]["semantic5"]["ids"])
            selections={
                "full":list(texts),"dense5":direct(dense),
                "dense1_expand":expand(dense[:1],current),
                "dense3_expand":expand(dense[:3],current),
                "dense5_expand":expand(dense,current),
                "diverse3_expand":expand(diversified(dense,3),current)}
            if kind=="original":
                for a,b in (("dense1_expand","semantic1_expand"),("dense3_expand","semantic3_expand")):
                    assert set(selections[a])==set(prev["arms"][b]["ids"])
            result.append(dict(grouping=kind,query=q["id"],lang=q["lang"],gold=q["gold"],
                gold_sources=len({source[i] for i in q["gold"]}),
                diverse_seeds=len(diversified(dense,3)),
                arms={k:dict(ids=v,**measure(v,q["gold"],texts)) for k,v in selections.items()}))
    metrics=("hits","complete","occurrences","irrelevant","unique_bytes","read_bytes")
    summary={}
    for kind in ("original","split","rotated","singleton"):
        panel=[r for r in result if r["grouping"]==kind and r["lang"]!="control"]
        assert len(panel)==16
        summary[kind]=dict(separated=sum(r["gold_sources"]==2 for r in panel),
            arms={a:{m:sum(r["arms"][a][m] for r in panel) for m in metrics} for a in panel[0]["arms"]})
    out=dict(schema="source-topology-counterfactual-v1",source_commit=REF,source_sha=old["source_sha"],
             prior_sha=sha(prior_path.read_bytes()),vectors_sha=old["vectors_sha"],results=result,summary=summary,
             controls=[dict(grouping=r["grouping"],query=r["query"],arms={k:{m:v[m] for m in metrics} for k,v in r["arms"].items()}) for r in result if r["lang"]=="control"])
    with Path("results.json").open("x") as f:json.dump(out,f,indent=2,sort_keys=True);f.write("\n")
    print(json.dumps(summary,indent=2))
if __name__=="__main__":main(sys.argv[1])
