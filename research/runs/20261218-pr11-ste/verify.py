"""Check exported provider receipts, coverage, tools and the paired design offline."""
from pathlib import Path
import hashlib, json
from collections import Counter

root=Path(__file__).resolve().parent
load=lambda s:json.loads((root/s).read_bytes())
plan=load("plan.json")
runs=load("results.json")
audit=load("audit.json")["."]
assert hashlib.sha256((root/"plan.json").read_bytes()).hexdigest()=="3c5b9d3383a211c659b29ca8fcc47f0c8bd85ec06189b0be25a0a8c0968ab5e4"
tasks=plan["assignments"]
for a in "OS":
    for b in "OS":
        assert tasks[a+b]==tasks[a+"0"]+tasks["O"+b][len(tasks["O0"]):]
assert tasks["S0"].split("diff --git",1)[1]==tasks["O0"].split("diff --git",1)[1]
assert len(plan["manifest"])==71
assert set(runs)==set(audit)=={k+'-'+a for k,a in plan["order"]}
runs.update(load("repeat.json"))
audit.update(load("repeat-audit.json")["."])
assert set(runs)==set(audit) and len(runs)==40
totals=Counter()
partial=load('interruption.json')
required={'src/theseus_semantic_evidence/evaluator.py':248,'tests/test_evaluator.py':383,'docs/qa.md':109}
for k,r in sorted(runs.items()):
    a=audit[k]
    n=r['request_count']
    assert 0<n<=12 and n==len(r['turns'])
    assert r['wire_verified'] and r['prefix_verified'] and r['source_unchanged']
    missing=0
    for t in r['turns']:
        assert t['http']==200
        if not t['billing']['verified']:
            assert r['status']=='INCOMPLETE' and t['finish']==None
            if t['request_sha256'] not in partial:
                assert k=='m32-SS' and t['request_sha256']=='9c93944adf94b9ae2cd7149a6d46df49d112d8b1ba7bed256f8cec2f4dd7efbc'
                totals["unknown_usage"]+=1
                t['billing']=dict(input_tokens=0,output_tokens=0)
                continue
            b=partial[t['request_sha256']]
            assert b['cost']=='0'
            missing+=b['input_tokens']
            totals["provider_only_input"]+=b["input_tokens"]
            totals["provider_only_output"]+=b["output_tokens"]
            t['billing']=dict(input_tokens=0,output_tokens=0)
        else:
            assert t['billing']['cost']=='0'
    if missing==0 and k!='m32-SS':assert r['billing_verified'] and r['cost_usd']==0
    assert r['input']==sum(t['billing']['input_tokens'] for t in r['turns'])
    assert r['output']==sum(t['billing']['output_tokens'] for t in r['turns'])
    assert a['matched']+a['blank_both']+a['different']==n-1
    tools=a['tools']
    assert tools['correlated'] and tools['tool_requested']==tools['tool_observed']==tools['tool_results']
    if r['status']=='COMPLETED':
        assert r['native_final_matches'] and r['turns'][-1]['finish']=='stop'
    else:
        assert k=='m32-SS' or missing or r['stop_reason']=='request_budget_exhausted'
    totals.update(dict(requests=n,tools=tools['tool_results'],input=r['input'],output=r['output'],units=r['input']*(2 if k.startswith(('glm-','ergo-')) else 1),complete=int(r['status']=='COMPLETED'),strict=int(r['strict']),coverage=int(r['lines']==required),mismatch=a['different']))
    print(k,n,r['input'],r['output'],r['status'],r['strict'],r['lines']==required)
print(dict(totals))
transport=load('transport.json')
assert set(transport)==set(runs)
for k,v in transport.items():
    if v['timeouts'] or k=='m32-SS':
        assert runs[k]['status']=='INCOMPLETE' and not v['done'][-1]
    else:
        assert all(v['done']) and all(s=='WRITTEN' for s in v['delivery'])
