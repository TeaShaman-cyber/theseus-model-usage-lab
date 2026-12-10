"""Retrospective source-neighborhood replay, using only archived synthetic data."""
import gzip
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path
from neighborhood import direct, expand, interleave, measure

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
    raw=get("result/vectors.json.gz")
    assert old["source_sha"]==sha(wire(fixture)) and old["vectors_sha"]==sha(raw)
    v=json.loads(gzip.decompress(raw))
    rec=v["receipt"];roster=v["roster"]
    assert rec["provider_model"]=="@cf/baai/bge-m3"
    vectors=[]
    for i,r in enumerate(rec["requests"]):
        response=gzip.decompress(get(f"result/raw/bge-m3-{i}.raw.gz"))
        assert r["response_sha"]==sha(response)
        assert r["request_sha"]==sha(wire(dict(text=[x["text"] for x in roster[i*18:(i+1)*18]],truncate_inputs=False)))
        z=json.loads(response)["result"];assert z["shape"]==[18,1024]
        vectors.extend(z["data"])
    assert vectors==rec["vectors"] and len(vectors)==54
    sessions={s["id"]:{m["id"]:m["text"] for m in s["messages"]} for s in fixture["sessions"]}
    texts={mid:t for s in sessions.values() for mid,t in s.items()}
    assert len(texts)==39 and len(set(texts.values()))==36
    assert {x["text"] for x in roster[:36]}==set(texts.values())
    def unit(v):
        norm=math.hypot(*v);return [x/norm for x in v]
    normalized=[unit(v) for v in vectors[:36]]
    results=[]
    for qi,(q,row) in enumerate(zip(fixture["queries"],old["rows"],strict=True)):
        assert q["id"]==row["query"] and q["gold"]==row["gold"] and q["text"]==roster[36+qi]["text"]
        u=unit(vectors[36+qi])
        scores=[math.fsum(a*b for a,b in zip(u,w,strict=True)) for w in normalized]
        ranks=sorted(range(36),key=lambda j:(-scores[j],roster[j]["text"]))[:5]
        arms=row["arms"]
        assert [roster[j]["text"] for j in ranks]==[g["text"] for g in arms["semantic"]]
        for gs in arms.values():
            for g in gs:
                assert {(o["session_id"],o["message_id"]) for o in g["occurrences"]}=={(sid,mid) for sid,s in sessions.items() for mid,t in s.items() if t==g["text"]}
        recall=arms["recall"];dense=arms["semantic"]
        mix=interleave(recall,dense,5)
        selections={"full":list(texts),"recall5":direct(recall),"semantic5":direct(dense),"archived_hybrid5":direct(arms["hybrid"]),
                    "interleave5":direct(mix),"recall1_expand":expand(recall[:1],sessions),"semantic1_expand":expand(dense[:1],sessions),
                    "semantic3_expand":expand(dense[:3],sessions),"interleave3_expand":expand(mix[:3],sessions)}
        results.append(dict(query=q["id"],lang=q["lang"],gold=q["gold"],arms={k:dict(ids=ids,**measure(ids,q["gold"],texts)) for k,ids in selections.items()}))
    positive=[r for r in results if r["lang"]!="control"]
    metrics=("hits","complete","occurrences","irrelevant","unique_bytes","read_bytes")
    summary={k:{m:sum(r["arms"][k][m] for r in positive) for m in metrics} for k in results[0]["arms"]}
    out=dict(source_commit=REF,source_execution=get("result/source.txt").decode().strip(),source_sha=old["source_sha"],vectors_sha=old["vectors_sha"],dense_rank_checks=18,results=results,summary=summary,
             controls={r["query"]:{k:{m:v[m] for m in metrics} for k,v in r["arms"].items()} for r in results if r["lang"]=="control"})
    with Path("results.json").open("x") as f:json.dump(out,f,indent=2,sort_keys=True);f.write("\n")
    print(json.dumps(dict(summary=summary,controls=out["controls"]),indent=2))
if __name__=="__main__":main(sys.argv[1])
