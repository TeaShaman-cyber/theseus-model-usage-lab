from pathlib import Path
import run, urllib.parse, json
root=run.HERE
billing=run.load(root/'interruption.json')
for d in [root/'last/data/m32-SS',root/'data/ergo-S0']:
 r=run.load(d/'result.json')
 if r["billing_verified"]:continue
 assert r['wire_verified']
 for p in (d/'turns').glob('*/provider-response-meta.json'):
  rid=run.load(p)['headers']['X-Request-ID']
  b=run.get('/api/v1/usage/requests/'+urllib.parse.quote(rid,safe=''))
  assert b['cost']=='0'
  billing[run.sha((p.parent/'provider-request.json').read_bytes())]=dict(cost=b['cost'],input_tokens=b['usage']['input_tokens'],output_tokens=b['usage']['output_tokens'])
 assert all(t['request_sha256'] in billing for t in r['turns'])
(root/'interruption.json').write_text(json.dumps(billing))
print(len(billing))
