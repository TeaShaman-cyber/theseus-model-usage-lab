import hashlib, json
from pathlib import Path
from mixed import select, oracle

def enc(v):
    return json.dumps(v,ensure_ascii=False,separators=(",",":")).encode()

def main():
    old=json.loads(Path("../20261210-materialized-evidence/plan.json").read_text())
    rows=old["source_events"]
    assert len(rows)==96
    key="ORD-05"
    prior=next(r for r in reversed(rows) if r["key"]==key)
    # Two explicitly appended full replacement events, not in-place edits.
    rows += [dict(prior,seq=97,state="cancelled"),
             dict(prior,seq=98,state="open",category="tea",depot="north",units=4,price_cents=623)]
    current=select(rows,("state",98))
    queries=[
        ("current",("state",98),"At checkpoint 98, compute the total cents of open tea orders in the north depot."),
        ("asof",("state",37),"At historical checkpoint 37, compute the total cents of open tea orders in the north depot."),
        ("history",("cancellations",98,key),"Through checkpoint 98, count every cancelled replacement record of ORD-05, not just its current state.")
    ]
    system=("Fictional order ledger. Each record completely replaces the prior record for its key. "
            "For state questions use the latest sequence per key at the requested checkpoint; sum units times price_cents for qualifying orders. "
            "For cancellation history count each cancelled record for the requested key. "
            "The coverage declaration identifies which records are complete. If coverage is insufficient for the question, answer exactly NEED_ARCHIVE; do not guess. "
            "Otherwise answer exactly TOTAL=<integer>;EVENTS=<ascending contributing original sequence numbers separated by commas> "
            "or EVENTS=NONE if none. TOTAL is cents for state questions, count for cancellation questions. No explanation, no tools.")
    def request(q,coverage,records):
        text="Question: "+q+"\nCoverage: "+coverage+"\nRecords:\n"+"\n".join(
            f"{r['seq']}: "+"; ".join(f"{k}={v}" for k,v in r.items() if k!="seq") for r in records)
        return {"model":"deepseek/deepseek-v4.1-flash-1017:thinking","reasoning_effort":"low","max_tokens":2048,
            "stream":True,"stream_options":{"include_usage":True},
            "messages":[{"role":"system","content":system},{"role":"user","content":text}]}
    fixtures=[]
    for name,q,question in queries:
        projected=select(rows,q)
        n,ids=oracle(rows,q)
        assert ids and all(rows[r["seq"]-1]==r for r in projected)
        # Reconstruct the answer from supplied witnesses alone.
        assert oracle(projected,q)==(n,ids) if max(r["seq"] for r in projected)==q[1] else True
        if q[0]=="state":
            eligible=[r for r in projected if (r["state"],r["category"],r["depot"])==("open","tea","north")]
            assert (sum(r["units"]*r["price_cents"] for r in eligible),[r["seq"] for r in eligible])==(n,ids)
            cover=f"Complete latest record for every key as of checkpoint {q[1]} only; earlier versions not included."
        else:
            assert projected==[r for r in rows if r["key"]==key]
            eligible=[r for r in projected if r["state"]=="cancelled"]
            assert (len(eligible),[r["seq"] for r in eligible])==(n,ids)
            cover=f"Complete event history for key {key} through checkpoint 98 only."
        expected=f"TOTAL={n};EVENTS="+",".join(map(str,ids))
        reqs={"full":request(question,"Complete immutable ledger through checkpoint 98.",rows),
              "restored":request(question,cover,projected)}
        if name!="current":
            reqs["missing"]=request(question,"Complete latest record for every key as of checkpoint 98 only; earlier versions not included.",current)
        order=["full","restored"] if name=="current" else ["missing","restored","full"] if name=="asof" else ["full","missing","restored"]
        fixtures.append({"case":name,"order":order,"query":q,"expected":expected,
                         "expected_by_arm":{a:"NEED_ARCHIVE" if a=="missing" else expected for a in order},
                         "expected_total":n,"expected_events":ids,"requests":reqs,
                         "record_counts":{"full":len(rows),"restored":len(projected),"missing":len(current) if name!="current" else None},
                         "request_sha256":{a:hashlib.sha256(enc(b)).hexdigest() for a,b in reqs.items()}})
    plan={"schema":"mixed-temporal-evidence-v1","source_events":rows,"fixtures":fixtures,"max_attempts":8,
          "scope":"Prior calibration ledger plus two authored corrections. Independent stateless queries in fixed order; missing controls and predetermined restoration, not live autonomous retrieval or same-session history."}
    p=Path("plan.json")
    with p.open("x") as f:json.dump(plan,f,indent=2,ensure_ascii=False);f.write("\n")
    print(json.dumps({"plan_sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"cases":[{k:f[k] for k in ("case","order","expected","record_counts")} for f in fixtures]}))

if __name__=="__main__":
    main()
