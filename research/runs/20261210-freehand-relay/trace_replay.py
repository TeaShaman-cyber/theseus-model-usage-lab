"""Retrospective metadata projection of the retained synthetic Freehand journal.
No model requests; do not infer real inference or original collector delivery.
"""
import hashlib,json,sys
from pathlib import Path
P=Path(__file__).resolve().parent
Q=P/"qualification"
H=P/"relay-qualified/research/deepseek-harness"
sys.path.insert(0,str(H))
from reviewer_telemetry import SpanTree,attributes,export
sys.path.insert(0,str(P/"upstream/src"))
from freehand.runtime.calltrace import Reader
assert Path(__import__("reviewer_telemetry").__file__).resolve().parent==H.resolve()
r=json.loads((Q/"report.json").read_bytes())
assert r["live_provider_calls"]==0 and r["native_request_reconstruction"]==3
t=Reader(Q/"native-trace")
assert sorted(t.requests)==[1,2,3]
def sha(b):return hashlib.sha256(b).hexdigest()
def ns(s):return round(s*1e9)
tree=SpanTree("SYNTHETIC_FIXTURE")
for row in r["external_attempts"]:
    n=row["n"]
    raw=(Q/f"external/{n}-request.json").read_bytes()
    response=(Q/f"external/{n}-response.sse").read_bytes()
    assert t.check(n) and json.dumps(t.body(n)).encode()==raw
    assert sha(raw)==row["request_sha256"] and sha(response)==row["response_sha256"]
    assert response.endswith(b"data: [DONE]\n\n")
    req=t.requests[n]; resp,=t.responses[n]
    u=resp["usage"]
    tree.add("freehand.model","generation",ns(req["ts"]),ns(resp["ts"]),{
        "gen_ai.operation.name":"chat","gen_ai.provider.name":"mock",
        "reviewer.mock":True,"reviewer.replay":True,"reviewer.request_index":n,
        "reviewer.request_bytes":len(raw),"reviewer.response_bytes":len(response),
        "reviewer.stream_done":True,"reviewer.native_request_match":True,
        "gen_ai.usage.input_tokens":u["input_tokens"],
        "gen_ai.usage.output_tokens":u["output_tokens"],
        "gen_ai.usage.cached_input_tokens":u["input_tokens_details"]["cached_tokens"],
    },resp["ok"])
for e in t.edits:
    assert all(h in t.blobs for h in e["removed"])
    tree.add("freehand.context_edit","span",ns(e["ts"]),ns(e["ts"]),{
        "reviewer.replay":True,"reviewer.removed_items":len(e["removed"]),
        "reviewer.retained_items_verified":len(e["removed"]),
        "reviewer.added_items":len(e["added"]),"reviewer.result_items":len(e["after"])
    })
a,b=[json.loads((Q/f"external/phase{i}-meta.json").read_bytes()) for i in (1,2)]
assert a["session_id"]==b["session_id"] and a["status"]=="stopped_max_turns" and b["status"]=="done"
tree.add("freehand.replay","agent",ns(a["t0"]),ns(t.responses[3][0]["ts"]),{
    "reviewer.mock":True,"reviewer.replay":True,"reviewer.model_calls":3,
    "reviewer.native_request_matches":3,"reviewer.context_edits":1,
    "reviewer.same_session":True,"reviewer.completed":True,
    "reviewer.live_provider_calls":0,"reviewer.source_report_sha256":sha((Q/"report.json").read_bytes())
},root=True)
payload=tree.payload(r["upstream"])
payload["resourceSpans"][0]["resource"]["attributes"]=attributes({
    "service.name":"theseus-freehand-reviewer","service.version":r["upstream"],
    "deployment.environment.name":"reviewer-lab"})
def save(name,v):
    with (P/name).open("x") as f:json.dump(v,f,indent=2)
save("trace-replay-payload.json",payload)
receipt={"trace_id":tree.trace_id,"span_count":len(tree.spans),"kind":"retrospective synthetic metadata",
         "source_report_sha256":sha((Q/"report.json").read_bytes()),"live_provider_calls":0,
         "export":export(payload)}
save("trace-replay-receipt.json",receipt)
print(json.dumps(receipt,indent=2))
