"""Warm local document acquisition, not remote retrieval or model latency."""
import hashlib
import json
import random
import statistics
import time
from pathlib import Path
from coverage_select import select

p=Path("plan.json")
plan=json.loads(p.read_text())
manifest=plan["inventory"]
index={r["id"]:r for r in manifest}
def read(arm,case):
    started=time.perf_counter_ns()
    rows=json.loads(json.dumps(manifest))
    ids=[r["id"] for r in rows if r["available"]] if arm=="full" else select(rows,case["scopes"],["rate","usage"])[0]
    bodies=[]
    for i in ids:
        b=Path("documents",i+".txt").read_bytes()
        if hashlib.sha256(b).hexdigest()!=index[i]["sha256"]:raise ValueError("body changed")
        bodies.append("Document "+i+":\n"+b.decode())
    body="\n".join(bodies)
    elapsed=time.perf_counter_ns()-started
    assert ids==case["document_ids"][arm]
    assert case["requests"][arm]["messages"][1]["content"].endswith("Supplied document bodies:\n"+body)
    return dict(ns=elapsed,opens=len(ids),body_bytes=sum(len(Path("documents",i+".txt").read_bytes()) for i in ids),prompt_bytes=len(case["requests"][arm]["messages"][1]["content"].encode()))
rng=random.Random(231623)
records=[]
for case in plan["fixtures"]:
    for arm in ("full","selected"):read(arm,case)
    observations={a:[] for a in ("full","selected")}
    for _ in range(31):
        arms=["full","selected"];rng.shuffle(arms)
        for arm in arms:observations[arm].append(read(arm,case))
    for arm,values in observations.items():
        assert len({(v["opens"],v["body_bytes"],v["prompt_bytes"]) for v in values})==1
        records.append(dict(case=case["case"],arm=arm,median_ns=statistics.median(v["ns"] for v in values),
                            opens=values[0]["opens"],body_bytes=values[0]["body_bytes"],prompt_bytes=values[0]["prompt_bytes"],
                            samples_ns=[v["ns"] for v in values]))
out=dict(schema="local-warm-read-v1",plan_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),records=records)
with Path("read-measurement.json").open("x") as f:json.dump(out,f,indent=2);f.write("\n")
print(json.dumps({arm:{k:sum(r[k] for r in records if r["arm"]==arm) for k in ("median_ns","opens","body_bytes","prompt_bytes")} for arm in ("full","selected")}))
