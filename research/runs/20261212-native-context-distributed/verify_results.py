"""Offline verification of transferred synthetic finals and request receipts."""
import hashlib
import json
from pathlib import Path
from fixture import BASE,HEAD,witness
from repository_review import assess
from envelope import assess_envelope

def sha(b):return hashlib.sha256(b).hexdigest()
r=json.loads(Path("results.json").read_text())
p=json.loads(Path("plan.json").read_text())
for name,path in (("plan","plan.json"),("runner","run_native.py"),("fixture","fixture.py")):
    assert r[name+"_sha256"]==sha(Path(path).read_bytes())
assert r["witness"]==p["witness"]==witness()
for x,(m,a) in zip(r["results"],p["order"],strict=True):
    assert x["model"]==p["models"][m] and x["arm"]==a
    assert all(x[k] for k in ("native_completed","wire_verified","source_unchanged","prefix_verified","native_final_matches","billing_verified"))
    assert x["tool_facts"]["correlated"] and x["tool_facts"]["tool_requested"]==x["tool_facts"]["tool_results"]==x["tool_facts"]["tool_observed"]
    assert x["observed"]=={k:list(range(1,len(v.splitlines())+1)) for k,v in HEAD.items()}
    raw=x["raw_final"]
    assert sha(raw.encode())==x["final_sha256"]
    obs={k:set(v) for k,v in x["observed"].items()}
    try:
        strict=assess(raw,HEAD,set(HEAD),obs)
    except ValueError:
        strict=None
    assert (strict is not None)==x["strict_accepted"]
    decoded=assess_envelope(raw,HEAD,set(HEAD),obs)
    assert decoded["encoding"]==x["encoding"] and x["candidate_accepted"]
    checked=decoded["review"]
    assert checked["coverage"]==x["coverage"]=="PARTIAL"
    assert checked["unresolved"] and not checked["unread_target_lines"]
    findings={f["line"]:f for f in checked["findings"]}
    assert len(checked["findings"])==2 and set(findings)=={2,5}
    assert all(f["path"]=="schedule.py" for f in findings.values())
    assert "85" in findings[2]["expected"] and "90" in findings[2]["observed"]
    assert "6" in findings[5]["expected"] and "5" in findings[5]["observed"]
    assert x["supported_primary_findings"]==2 and x["extra_findings"]==0
    assert x["request_count"]==len(x["turns"])
    assert x["input_tokens"]==sum(t["usage"]["prompt_tokens"] for t in x["turns"])
    assert x["output_tokens"]==sum(t["usage"]["completion_tokens"] for t in x["turns"])
    assert x["quota_delta"]==x["input_tokens"]*(2 if m=="glm" else 1)
    assert all(t["http"]==200 and t["stream_done"] and not t["truncated"] and t["delivery"]=="WRITTEN" and t["billing"]["verified"] and t["billing"]["cost"]=="0" and t["billing"]["input_tokens"]==t["usage"]["prompt_tokens"] and t["billing"]["output_tokens"]==t["usage"]["completion_tokens"] for t in x["turns"])
# Check counterexamples to secondary claims in the retained final answers.
base={};head={}
exec(compile(BASE["schedule.py"],"authored_base","exec"),base)
exec(compile(HEAD["schedule.py"],"authored_head","exec"),head)
rules={"session_minutes":25,"break_minutes":5,"block_minutes":15}
assert [head["elapsed_minutes"](n,rules)-base["elapsed_minutes"](n,rules) for n in (1,2,3,4)]==[5]*4
assert head["billed_blocks"](1,rules)==base["billed_blocks"](1,rules)==2
rules10=dict(rules,session_minutes=10)
assert (base["billed_blocks"](3,rules10),head["billed_blocks"](3,rules10))==(3,2)
rows=r["results"]
summary=dict(sessions=len(rows),requests=sum(x["request_count"] for x in rows),tools=sum(x["tool_facts"]["tool_results"] for x in rows),strict=sum(x["strict_accepted"] for x in rows),candidate=sum(x["candidate_accepted"] for x in rows),supported_primary_findings=sum(x["supported_primary_findings"] for x in rows),partial=sum(x["coverage"]=="PARTIAL" for x in rows),input_tokens=sum(x["input_tokens"] for x in rows),output_tokens=sum(x["output_tokens"] for x in rows),quota_delta=sum(x["quota_delta"] for x in rows),cost_usd=sum(x["cost_usd"] for x in rows))
assert summary==r["summary"]==dict(sessions=6,requests=20,tools=41,strict=1,candidate=6,supported_primary_findings=12,partial=6,input_tokens=42739,output_tokens=8373,quota_delta=59732,cost_usd=0)
print("Six synthetic finals, 20 request receipts and secondary counterexamples verified")
