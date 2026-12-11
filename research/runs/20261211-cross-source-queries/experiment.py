"""Frozen task decomposition pilot; no model answer or live external search."""
import hashlib
import json
import random
import statistics
import time
from pathlib import Path
from search import build,rank,union,score

def main():
    raw=Path("fixture.json").read_bytes()
    f=json.loads(raw)
    docs=f["documents"];tasks=f["tasks"]
    bodies={d["id"]:d["text"] for d in docs}
    assert len(bodies)==len(docs)==30
    start=time.perf_counter_ns()
    db=build(docs)
    build_ns=time.perf_counter_ns()-start
    def acquire(t,arm):
        start=time.perf_counter_ns()
        if arm=="full":
            ids=list(bodies);queries=0;hits=len(ids)
        elif arm in ("direct6","direct12"):
            ids=rank(db,t["direct"],int(arm[6:]));queries=1;hits=len(ids)
        elif arm=="parts6":
            limits=[6//len(t["parts"])]*len(t["parts"])
            lists=[rank(db,q,k) for q,k in zip(t["parts"],limits,strict=True)]
            ids=union(lists,6);queries=len(lists);hits=sum(map(len,lists))
        else:raise ValueError("arm")
        packet=[(i,bodies[i]) for i in ids]
        text=json.dumps(packet,ensure_ascii=False,separators=(",",":")).encode()
        ns=time.perf_counter_ns()-start
        return dict(ids=ids,queries=queries,ranked_rows=hits,body_bytes=sum(len(bodies[i].encode()) for i in ids),packet_bytes=len(text),ns=ns)
    arms=("full","direct6","direct12","parts6")
    results=[];rng=random.Random(231211)
    for t in tasks:
        obs={a:[] for a in arms}
        for a in arms:acquire(t,a)
        for _ in range(31):
            order=list(arms);rng.shuffle(order)
            for a in order:obs[a].append(acquire(t,a))
        for a in arms:
            xs=obs[a];r=xs[0]
            assert all({k:v for k,v in x.items() if k!="ns"}=={k:v for k,v in r.items() if k!="ns"} for x in xs)
            results.append(dict(task=t["id"],arm=a,**{k:v for k,v in r.items() if k!="ns"},**score(r["ids"],t["gold"]),
                gold=t["gold"],median_ns=statistics.median(x["ns"] for x in xs),samples_ns=[x["ns"] for x in xs]))
    db.close()
    positive=[r for r in results if r["gold"]]
    metrics=("hits","complete","irrelevant","queries","ranked_rows","body_bytes","packet_bytes","median_ns")
    summary={a:{m:sum(r[m] for r in positive if r["arm"]==a) for m in metrics} for a in arms}
    out=dict(schema="cross-source-lexical-pilot-v1",fixture_sha256=hashlib.sha256(raw).hexdigest(),
        index_build_ns=build_ns,results=results,summary=summary)
    with Path("results.json").open("x") as h:json.dump(out,h,indent=2);h.write("\n")
    print(json.dumps(dict(summary=summary,per_task=[{k:r[k] for k in ("task","arm","ids","hits","complete","queries")} for r in results]),indent=2))
if __name__=="__main__":main()
