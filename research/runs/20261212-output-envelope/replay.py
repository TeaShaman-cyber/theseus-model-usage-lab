"""Replay exact synthetic finals with original validator and framing candidate."""
import hashlib
import json
from pathlib import Path
import runpy
from repository_review import assess
from envelope import assess_envelope

def sha(b):return hashlib.sha256(b).hexdigest()
prior=Path("../20261211-native-context-pilot")
fixture=runpy.run_path(str(prior/"fixture.py"))
sources=fixture["HEAD"]
p=prior/"results.json"
original=json.loads(p.read_bytes())
assert sha(p.read_bytes())=="45b6b88337ad8ef97bdaca905da15962009f7effc791ca415dccba260f4fdcaf"
out=[]
for x in original["results"]:
    raw=x["raw_final"]
    assert sha(raw.encode())==x["final_sha256"]
    observed={k:set(v) for k,v in x["observed"].items()}
    try:
        strict=assess(raw,sources,set(sources),observed)
    except ValueError:
        strict=None
    assert (strict is not None)==x["strict_accepted"]
    candidate=assess_envelope(raw,sources,set(sources),observed)
    assert candidate["review"]==x["decoded_review"]
    assert candidate["review"]["coverage"]=="PARTIAL"
    assert candidate["review"]["unresolved"]
    if strict is not None:assert strict==candidate["review"]
    out.append(dict(model=x["model"],arm=x["arm"],final_sha256=x["final_sha256"],
        original_strict=strict is not None,encoding=candidate["encoding"],
        candidate_accepted=True,coverage=candidate["review"]["coverage"],
        unresolved_count=len(candidate["review"]["unresolved"]),
        findings_count=len(candidate["review"]["findings"])))
result=dict(schema="output-envelope-replay-v1",prior_sha256=sha(p.read_bytes()),results=out,
            strict=sum(r["original_strict"] for r in out),candidate=sum(r["candidate_accepted"] for r in out),
            partial=sum(r["coverage"]=="PARTIAL" for r in out),new_inference_calls=0)
with Path("results.json").open("x") as f:json.dump(result,f,indent=2);f.write("\n")
print(json.dumps(result))
