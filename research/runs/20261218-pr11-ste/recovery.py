from pathlib import Path
import run, urllib.parse, json, shutil
root=run.HERE
plan=run.load(root/'plan.json')
failed=root/'data/m32-S0'
r=run.load(failed/'result.json')
assert not r['native_completed'] and r['wire_verified'] and r['request_count']==2
billing={}
for p in (failed/'turns').glob('*/provider-response-meta.json'):
 rid=run.load(p)['headers']['X-Request-ID']
 b=run.get('/api/v1/usage/requests/'+urllib.parse.quote(rid,safe=''))
 assert b['cost']=='0'
 billing[run.sha((p.parent/'provider-request.json').read_bytes())]=dict(cost=b['cost'],input_tokens=b['usage']['input_tokens'],output_tokens=b['usage']['output_tokens'])
assert set(billing)=={t['request_sha256'] for t in r['turns']}
run.save(root/'interruption.json',billing)
run.admit(r['model'])
d=root/'remaining'
d.mkdir()
for name in ['source','harness','prepare.py','run.py','summarize.py','audit.py']:
 (d/name).symlink_to(root/name) if name in ['source','harness'] else shutil.copyfile(root/name,d/name)
plan['order']=plan['order'][16:18]
assert all(k=='m32' and not (root/'data'/f'{k}-{a}').exists() for k,a in plan['order'])
run.save(d/'plan.json',plan)
print(plan['order'])
