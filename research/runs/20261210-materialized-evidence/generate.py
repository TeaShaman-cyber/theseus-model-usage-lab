"""Frozen synthetic complete-replacement event-stream comparison."""
import hashlib
import json
import random
from pathlib import Path
from projection import latest, score

def enc(value):
    return json.dumps(value, ensure_ascii=False, separators=(",",":")).encode()

def main():
    rng = random.Random(231049)
    ledger = []
    for cycle in range(8):
        keys=list(range(1,13))
        rng.shuffle(keys)
        for k in keys:
            # Every key gets a complete replacement record each cycle.
            # Cancellation, restoration and changes of category/depot remain visible.
            status="cancelled" if (k+cycle)%5==0 else "open"
            category="tea" if (k+cycle)%4!=0 else "cup"
            depot="north" if (k+cycle//2)%3!=0 else "south"
            ledger.append(dict(seq=len(ledger)+1,key=f"ORD-{k:02d}",state=status,
                category=category,depot=depot,units=rng.randrange(1,7),
                price_cents=rng.randrange(100,999)))
    instruction=(
        "You are given an invented order ledger at a stated checkpoint. "
        "Each record completely replaces the prior record for its key. "
        "The greatest sequence number for each key is authoritative. "
        "The supplied data is either the complete prefix or the exact latest record "
        "for every key at that checkpoint. Retain cancelled records as replacements. "
        "Calculate the total integer cents of current orders with state=open, "
        "category=tea and depot=north, using units times price_cents. "
        "Return exactly TOTAL=<integer>;EVENTS=<comma-separated ascending sequence numbers "
        "of all contributing records>, or EVENTS=NONE if there are no contributing records. "
        "Use only the supplied synthetic data; do not call tools."
    )
    def render(rows):
        return "\n".join(f"{r['seq']}: "+"; ".join(f"{k}={v}" for k,v in r.items() if k!="seq") for r in rows)
    fixtures=[]
    previous=[]
    start=0
    for i,stop in enumerate((24,48,96)):
        prefix=ledger[:stop]
        projected=latest(prefix)
        assert latest(previous+ledger[start:stop])==projected
        previous=projected
        start=stop
        assert len(projected)==12
        assert all(prefix[r["seq"]-1]==r for r in projected)
        # Independent oracle: each key's last record by backward search.
        keyset=sorted({r["key"] for r in prefix})
        oracle=[next(r for r in reversed(prefix) if r["key"]==k) for k in keyset]
        assert projected==sorted(oracle,key=lambda r:r["seq"])
        eligible=[r for r in oracle if r["state"]=="open" and r["category"]=="tea" and r["depot"]=="north"]
        total=sum(r["units"]*r["price_cents"] for r in eligible)
        evidence=sorted(r["seq"] for r in eligible)
        assert score(prefix)==score(projected)==(total,evidence)
        assert 3<=len(evidence)<=8
        arms={}
        for arm,rows in [("full",prefix),("latest",projected)]:
            data=f"Checkpoint sequence: {stop}\nRecords (original sequence numbers):\n"+render(rows)
            body={"model":"deepseek/deepseek-v4.1-flash-1017:thinking","reasoning_effort":"low",
                "max_tokens":2048,"stream":True,"stream_options":{"include_usage":True},
                "messages":[{"role":"system","content":instruction},{"role":"user","content":data}]}
            arms[arm]=body
        expected=f"TOTAL={total};EVENTS="+(",".join(map(str,evidence)) if evidence else "NONE")
        fixtures.append(dict(case=f"checkpoint-{stop}",order=["full","latest"] if i%2==0 else ["latest","full"],
            expected=expected,expected_total=total,expected_events=evidence,
            records={"full":len(prefix),"latest":len(projected)},
            requests=arms,request_sha256={k:hashlib.sha256(enc(v)).hexdigest() for k,v in arms.items()},
            evidence_bytes={k:len(v["messages"][1]["content"].encode()) for k,v in arms.items()}))
    plan={"schema":"synthetic-complete-replacement-projection-v1",
          "scope":"Three independent checkpoint queries over one synthetic ledger, not a live agent loop; latest-record projection is task-domain specific and not a history archive.",
          "source_events":ledger,"fixtures":fixtures,"max_attempts":6}
    p=Path("plan.json")
    with p.open("x") as f: json.dump(plan,f,indent=2,ensure_ascii=False);f.write("\n")
    print(json.dumps({"plan_sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"cases":[{k:f[k] for k in ("case","order","expected","records","evidence_bytes","request_sha256")} for f in fixtures]}))

if __name__=="__main__":
    main()
