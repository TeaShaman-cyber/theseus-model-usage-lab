"""Reissue only observed incomplete slots; preserve original runs and exact prompts."""
import ast,copy,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def sha(x):return hashlib.sha256(x).hexdigest()
def dump(x):return json.dumps(x,ensure_ascii=False,indent=2)+"\n"
def compact(x):return json.dumps(x,ensure_ascii=False,separators=(",",":")).encode()
def main():
 catalog=json.loads((ROOT/'catalog.json').read_bytes())
 ids={m['id']:m for m in catalog['data']}
 schedule=[]; candidates=[]
 for run in ('20261205-nanogpt-screen','20261205-nanogpt-crap'):
  prev=ROOT.parent/run
  for s in json.loads((prev/'schedule.json').read_text())['order']:
   old=prev/'slots'/s['id']; result=json.loads((old/'result.json').read_text())
   if result['status']!='INCOMPLETE': continue
   raw=(old/'plan.json').read_bytes()
   assert sha(raw)==s['plan_sha256']
   d=json.loads(raw);q=d['request'];w=q['wire'];mid=w['model']
   m=ids[mid]
   original_cap=w['max_tokens']
   w['max_tokens']=min(65536,m['max_output_tokens']) if m.get('max_output_tokens') else original_cap
   assert w['max_tokens']>=original_cap
   assert sha(w['messages'][0]['content'].encode())==q['prompt_sha256']
   q['wire_sha256']=sha(compact(w))
   d.update(recovery_of={'run':run,'slot':s['id'],'plan_sha256':sha(raw),'result_sha256':sha((old/'result.json').read_bytes()),'http':result.get('http'),'deadline_kind':result.get('deadline_kind'),'finish':result.get('finish')},network={'header':120,'body':1800,'total':1920,'socket':1920},catalog_sha256=sha((ROOT/'catalog.json').read_bytes()))
   p=ROOT/'slots'/s['id'];p.mkdir(parents=True)
   content=dump(d).encode(); pin=sha(content)
   (p/'plan.json').write_bytes(content)
   probe=(old/'probe.py').read_text()
   for before,after in [(sha(raw),pin),('timeout=120','timeout=1920'),('NetworkDeadlines(120, 240, 300)','NetworkDeadlines(120, 1800, 1920)'),('from response_journal import final_content','from response_journal import final_content\nimport sys\nsys.path.insert(0,str(Path(__file__).resolve().parents[2]))\nfrom http_error import summarize'),('            if response.status != 200 or "text/event-stream" not in response.getheader("Content-Type", ""):', '            if response.status != 200:\n                with window.body() as check:\n                    raw_error = response.read(8193)\n                    check()\n                row.update(summarize(raw_error))\n                row["error_body_truncated"] = len(raw_error)>8192\n            if response.status != 200 or "text/event-stream" not in response.getheader("Content-Type", ""):')]:
    assert probe.count(before)==1, before
    probe=probe.replace(before,after)
   ast.parse(probe);(p/'probe.py').write_text(probe)
   schedule.append({**s,'plan_sha256':pin,'wire_sha256':q['wire_sha256'],'prior_run':run})
   candidates.append({'id':s['id'],'model':mid,'max_tokens':w['max_tokens'],'prior_http':result['http'],'prior_reason':result.get('deadline_kind') or result.get('finish') or 'http_error'})
 assert len(schedule)==14
 # Fast known transport errors first, then original order.
 schedule.sort(key=lambda s:0 if json.loads((ROOT/'slots'/s['id']/'plan.json').read_text())['recovery_of']['http']==503 else 1)
 (ROOT/'schedule.json').write_text(dump({'status':'FROZEN_BEFORE_INFERENCE','order':schedule,'max_attempts':14,'max_concurrency':6,'stop':'One authorized reattempt per incomplete slot; no further automatic retries or paid fallback.'}))
 (ROOT/'candidates.json').write_text(dump(candidates))
if __name__=='__main__':main()
