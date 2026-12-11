"""Post-reveal count-matched direct-query diagnostic, not prospective evidence."""
import json
from pathlib import Path
from search import build, rank, score
f=json.loads(Path("fixture.json").read_text())
r=json.loads(Path("results.json").read_text())
docs={d["id"]:d["text"] for d in f["documents"]}
db=build(f["documents"])
out=[]
for t in f["tasks"]:
    p=next(x for x in r["results"] if x["task"]==t["id"] and x["arm"]=="parts6")
    ids=rank(db,t["direct"],len(p["ids"]))
    assert len(ids)==len(p["ids"])
    out.append(dict(task=t["id"],ids=ids,**score(ids,t["gold"]),
        body_bytes=sum(len(docs[i].encode()) for i in ids)))
db.close()
s={k:sum(x[k] for x in out if x["task"]!="absent") for k in ("hits","complete","body_bytes","irrelevant")}
with Path("diagnostic.json").open("x") as h:
    json.dump(dict(status="POST_REVEAL",summary=s,results=out),h,indent=2);h.write("\n")
print(json.dumps(dict(summary=s,results=out)))
