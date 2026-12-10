import json, hashlib, urllib.request, urllib.error, urllib.parse, time, re, sys
from pathlib import Path
base='https://nanogpt.int.exe.xyz'
root=Path(__file__).parent
def sha(b):return hashlib.sha256(b).hexdigest()
p=root/'plan.json'
assert sha(p.read_bytes())=='87ef027c0ef4894f51cc77af97a6deaca62dbd431c9bdbc92a3cc43e171de77f'
plan=json.loads(p.read_text())
def enc(x):return json.dumps(x,ensure_ascii=False,separators=(',',':')).encode()
def write(p,x):
 with p.open('x') as f:json.dump(x,f,indent=2,ensure_ascii=False);f.write('\n');f.flush()
def get(path):
 with urllib.request.urlopen(base+path,timeout=15) as r:return json.load(r)
def subscription():
 u=get('/api/subscription/v1/usage');a=u.get('routing',{})
 assert u.get('active') is True and u.get('allowOverage') is False
 assert a.get('billingMode')=='subscription_only' and a.get('subscriptionRequestsPermitted') is True and a.get('subscriptionQuotaAvailable') is True and a.get('paidSpendPolicyAllowsBalance') is False and a.get('paidOverageEnabled') is False
 return u['weeklyInputTokens']['remaining']
catalog=get('/api/personalized/v1/models?detailed=true')
entries=[x for x in catalog['data'] if x.get('id')=='deepseek/deepseek-v4.1-flash-1017:thinking']
assert len(entries)==1 and entries[0]['subscription']['included'] is True and entries[0]['subscription']['inputTokenMultiplier']==1
pairs=[(f,a) for f in plan['fixtures'] for a in f['order']]
assert len(pairs)==plan['max_attempts']==8
pair_index=int(sys.argv[1]);assert 0<=pair_index<3
start=(0,2,5)[pair_index]
stop=(2,5,8)[pair_index]
for f,a in pairs[:start]:
 r=json.loads((root/(f['case']+'-'+a+'.result.json')).read_text())
 assert r['status']=='COMPLETE' and r['stream_done'] and r['finish']=='stop' and not r['tool_call_emitted'] and r['cost']==0
for f,arm in pairs[start:stop]:
 name=f['case']+'-'+arm
 assert not (root/(name+'.reservation.json')).exists()
 row={'case':f['case'],'arm':arm,'status':'RESERVED','http':None,'stream_done':False,'finish':None,'usage':None,'cost':None}
 try:
  row['quota_before']=subscription()
  body=enc(f['requests'][arm]);row['request_sha256']=sha(body)
  assert row['request_sha256']==f['request_sha256'][arm]
  write(root/(name+'.reservation.json'),row)
  started=time.monotonic();chunks=[];digest=hashlib.sha256();total=0;rid=None;tool_call=False
  req=urllib.request.Request(base+'/api/v1/chat/completions',data=body,headers={'Content-Type':'application/json'},method='POST')
  with urllib.request.urlopen(req,timeout=45) as r:
   row['http']=r.status;rid=r.headers.get('X-Request-ID')
   write(root/(name+'.header.json'),{'request_id':rid,'http':r.status})
   for line in r:
    total+=len(line);digest.update(line)
    if total>2*1024*1024 or time.monotonic()-started>85:raise ValueError('bounded stream exceeded')
    if not line.startswith(b'data:'):continue
    data=line[5:].strip()
    if data==b'[DONE]':row['stream_done']=True;break
    e=json.loads(data)
    if e.get('error'):raise ValueError('provider stream error')
    if isinstance(e.get('usage'),dict):
     u=e['usage'];row['usage']={k:u.get(k) for k in ('prompt_tokens','completion_tokens','total_tokens')}
     details=u.get('prompt_tokens_details')
     row['usage']['cached_tokens']=details.get('cached_tokens') if isinstance(details,dict) else None
     if 'cost' in u:row['cost']=u['cost']
    if isinstance(e.get('x_nanogpt_pricing'),dict) and 'cost' in e['x_nanogpt_pricing']:
     c=e['x_nanogpt_pricing']['cost']
     if row['cost'] is not None and float(row['cost'])!=float(c):raise ValueError('conflicting costs')
     row['cost']=c
    for ch in e.get('choices') or []:
     if ch.get('index',0)!=0:continue
     delta=ch.get('delta') or {}
     if delta.get('tool_calls'):tool_call=True
     if isinstance(delta.get('content'),str):chunks.append(delta['content'])
     if ch.get('finish_reason') is not None:row['finish']=ch['finish_reason']
  row['seconds']=round(time.monotonic()-started,3);row['stream_sha256']=digest.hexdigest()
  answer=''.join(chunks).strip()
  m=re.fullmatch(r'TOTAL=(0|[1-9][0-9]*);EVENTS=(NONE|[1-9][0-9]*(?:,[1-9][0-9]*)*)',answer)
  events=[] if m and m[2]=='NONE' else list(map(int,m[2].split(','))) if m else None
  row.update(format_valid=bool(m),total_correct=(int(m[1])==f['expected_total']) if m else None,events_correct=(events==f['expected_events']) if m else None,exact_correct=answer==f['expected_by_arm'][arm],answer_sha256=sha(answer.encode()),tool_call_emitted=tool_call,answer=answer if m or answer=='NEED_ARCHIVE' else None)
  if events is not None:
   a,b=set(events),set(f['expected_events'])
   row.update(event_true_positive=len(a&b),event_false_positive=len(a-b),event_false_negative=len(b-a),duplicate_events=len(events)-len(a))
  row['quota_after']=subscription();row['quota_delta']=row['quota_before']-row['quota_after']
  row['status']='COMPLETE' if row['stream_done'] and row['finish']=='stop' and not tool_call else 'INCOMPLETE'
  if rid:
   try:
    bill=get('/api/v1/usage/requests/'+urllib.parse.quote(rid,safe=''))
    u=bill.get('usage',{})
    row['billing']={'http':200,'cost':bill.get('cost'),'currency':bill.get('currency'),'input_tokens':u.get('input_tokens'),'output_tokens':u.get('output_tokens')}
    if row['cost'] is None:row['cost']=bill.get('cost')
    elif float(row['cost'])!=float(bill['cost']):raise ValueError('billing disagreement')
   except urllib.error.HTTPError as ex:row['billing']={'http':ex.code}
  write(root/(name+'.result.json'),row)
 except urllib.error.HTTPError as ex:
  row.update(status='HTTP_ERROR',http=ex.code);write(root/(name+'.result.json'),row)
 except Exception as ex:
  row.update(status='ERROR',error_class=type(ex).__name__);write(root/(name+'.result.json'),row)
 print(json.dumps({k:v for k,v in row.items() if k not in ('quota_before','quota_after')}),flush=True)
 if row['status']!='COMPLETE' or row['cost'] is None or float(row['cost'])!=0:break
