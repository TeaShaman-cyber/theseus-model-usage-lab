import json,sys,hashlib,math
from pilot import fixtures,score
r=json.load(open(sys.argv[1]))
cases=fixtures()
assert r['fixture_sha256']==hashlib.sha256(json.dumps(cases,sort_keys=True,separators=(',',':')).encode()).hexdigest()
assert r['model']=='Qwen/Qwen2.5-0.5B-Instruct' and r['revision']=='7ae557604adf67be50417f59c2c2f167def9a775'
assert r['files']['model.safetensors']=='fdf756fa7fcbe7404d5c60e26bff1a0c8b8aa1f72ced49e7dd0210fe288fb7fe'
assert r['max_new_tokens']==12
assert len(r['rows'])==24
pairs={}
for c in cases:
    a={x['form']:x for x in r['rows'] if x['id']==c['id']}
    assert set(a)=={'verbose','compact'}
    for x in a.values():
        assert x['gold']==c['gold'] and score(x['raw'],c['gold'])==(x['valid'],x['correct'])
        assert x['input_tokens']==len(x['input_ids']) and x['output_tokens']==len(x['output_ids']) and 1<=x['output_tokens']<=12
        assert all(type(t) is int and t>=0 for t in x['input_ids']+x['output_ids'])
        assert math.isfinite(x['seconds']) and x['seconds']>=0
    pairs[c['id']]=a
out={}
for form in ('verbose','compact'):
    rows=[a[form] for a in pairs.values()]
    out[form]={k:sum(x[k] for x in rows) for k in ('correct','valid','input_tokens','output_tokens','seconds')}
out['wins']=sum(a['compact']['correct'] and not a['verbose']['correct'] for a in pairs.values())
out['losses']=sum(a['verbose']['correct'] and not a['compact']['correct'] for a in pairs.values())
print(json.dumps(out,indent=2))
