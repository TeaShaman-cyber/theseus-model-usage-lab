from pathlib import Path
import json,hashlib
D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
plan=read(D/'plan.json')
out={}
for key,arm in plan['order']:
 name=key+'-'+arm
 d=D/'data'/name
 if not (d/'result.json').exists():continue
 r=read(d/'result.json')
 turns={sha(p):p for p in (d/'turns').glob('*/provider-request.json')}
 usage=r.get('turns',[])
 item={k:r.get(k) for k in ('status','failure','seconds','request_count','billing_verified','cost_usd','quota_delta','source_unchanged','prefix_verified','wire_verified','native_final_matches','stop_reason')}
 item['strict']='review' in r
 item['input']=sum(t['billing']['input_tokens'] for t in usage if t['billing']['verified'])
 item['output']=sum(t['billing']['output_tokens'] for t in usage if t['billing']['verified'])
 item['turns']=[]
 for t in usage:
  p=turns[t['request_sha256']]
  b=read(p)
  assert sha(p.parent/'provider-response.sse')==t['response_sha256']
  assert b['model']==plan['models'][key]
  assert b['reasoning_effort']==('high' if key=='glm' else 'low')
  assert sorted(x['function']['name'] for x in b['tools'])==['glob','grep','read']
  if key=='new':assert b['parallel_tool_calls'] is True
  assert any(m.get('content')==plan['assignments'][arm] for m in b['messages'] if m['role']=='user')
  item['turns'].append({k:t[k] for k in ('request_sha256','response_sha256','finish','billing','http')})
  calls=[m for m in b['messages'] if m['role']=='assistant' and m.get('tool_calls')]
  item['batches']=[[x['function']['name'] for x in m['tool_calls']] for m in calls]
  item['history_with_reasoning']=sum(bool(m.get('reasoning_content')) for m in calls)
  f=p.parent/'provider-final.json'
  if f.exists():item['final']=read(f)['final_content']
 item['lines']={k:len(v) for k,v in r.get('observed',{}).items() if k in ['src/theseus_semantic_evidence/evaluator.py','docs/qa.md','tests/test_evaluator.py']}
 out[name]=item
print(json.dumps(out,ensure_ascii=False))
