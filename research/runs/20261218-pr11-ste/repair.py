from pathlib import Path
import run, urllib.parse, json, shutil
root=run.HERE
plan=run.load(root/'plan.json')
billing=run.load(root/'interruption.json')
for failed in (root/'remaining/data').iterdir():
 r=run.load(failed/'result.json')
 if r["billing_verified"]:continue
 assert not r["native_completed"] and r["wire_verified"]
 for p in (failed/'turns').glob('*/provider-response-meta.json'):
  rid=run.load(p)['headers']['X-Request-ID']
  b=run.get('/api/v1/usage/requests/'+urllib.parse.quote(rid,safe=''))
  assert b['cost']=='0'
  billing[run.sha((p.parent/'provider-request.json').read_bytes())]=dict(cost=b['cost'],input_tokens=b['usage']['input_tokens'],output_tokens=b['usage']['output_tokens'])
 assert all(t['request_sha256'] in billing for t in r['turns'])
 run.admit(r['model'])
(root/'interruption.json').write_text(json.dumps(billing))
print(len(billing))
if not (root/'remaining/data/m32-SS').exists():
 d=root/'last'
 d.mkdir()
 for name in ['source','harness','prepare.py','run.py','summarize.py','audit.py']:
  (d/name).symlink_to(root/name) if name in ['source','harness'] else shutil.copyfile(root/name,d/name)
 plan['order']=[['m32','SS']]
 run.save(d/'plan.json',plan)
