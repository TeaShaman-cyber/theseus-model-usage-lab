"""Matched Qwen and Qwen-Coder CPU calibration on pinned numerical fixtures."""
import argparse
import hashlib
import json
from pathlib import Path
import urllib.request

from cpu_quality import QualityHandler, run_prompt, wire_payload
from cpu_schema_calibration import FAMILIES, task, quality, save
from numerical_pairs import CASES, packet

MODELS = ('qwen','coder05','coder15')
PROFILES = ('greedy','author')
PENALTY = {'qwen':1.1,'coder05':1.05,'coder15':1.1}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def payload(native, model, profile):
    if model not in MODELS or profile not in PROFILES:
        raise ValueError('unsupported profile')
    base=wire_payload(native)
    if profile=='greedy':
        return base
    body=json.loads(base)
    body.update(temperature=.7,top_p=.8,top_k=20,repeat_penalty=PENALTY[model],min_p=0)
    return json.dumps(body).encode()


def schedule(model,family):
    if model not in MODELS or family not in FAMILIES:
        raise ValueError('unsupported shard')
    rows=[]
    for i,case in enumerate(c for c in CASES if c.startswith(family+'-')):
        order=PROFILES if (FAMILIES.index(family)+i)%2==0 else PROFILES[::-1]
        prompt=task(case,'typed')
        native=json.dumps({'messages':[{'role':'user','content':prompt}]}).encode()
        for profile in order:
            rows.append({'model':model,'case':case,'profile':profile,
                         'prompt_sha256':digest(prompt.encode()),
                         'source_sha256':packet(case)['segments'][0]['source_sha256'],
                         'wire_sha256':digest(payload(native,model,profile))})
    return rows


def measure(pin):
    prompt=task(pin['case'],'typed')
    native=json.dumps({'messages':[{'role':'user','content':prompt}]}).encode()
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    req=urllib.request.Request('http://127.0.0.1:18080/apply-template',data=native,
                               headers={'Content-Type':'application/json'})
    with opener.open(req,timeout=10) as res:
        rendered=json.loads(res.read(65536))['prompt']
    if not isinstance(rendered,str) or prompt not in rendered:
        raise ValueError('template did not preserve prompt')
    class Handler(QualityHandler):
        def provider_payload(self, raw):
            return payload(raw,pin['model'],pin['profile'])
    result=run_prompt(None,prompt,'direct',handler=Handler)
    result['rendered_prompt']=rendered
    result['rendered_prompt_sha256']=digest(rendered.encode())
    result['requested_controls']=json.loads(payload(native,pin['model'],pin['profile']))
    del result['requested_controls']['messages']
    return result


def verify_row(row):
    pin,z=row['plan'],row['result']
    if z.get('prompt_sha256')!=pin['prompt_sha256']:
        raise ValueError('prompt mismatch')
    if z.get('request_sha256')!=pin['wire_sha256']:
        if not (z.get('request_sha256') is None and z.get('transport_complete') is False):
            raise ValueError('wire mismatch')
    if 'rendered_prompt' in z:
        if digest(z['rendered_prompt'].encode())!=z.get('rendered_prompt_sha256') or task(pin['case'],'typed') not in z['rendered_prompt']:
            raise ValueError('template mismatch')
    if row['quality']!=quality(pin,z):
        raise ValueError('quality replay mismatch')


def execute(model,family,path):
    plan=schedule(model,family)
    snapshot={'model':model,'family':family,'status':'RUNNING','rows':[]}
    with path.open('x') as out:
        json.dump(snapshot,out)
    for pin in plan:
        try:
            result=measure(pin)
        except Exception as exc:
            result={'prompt_sha256':pin['prompt_sha256'],'raw':'','transport_complete':False,
                    'execution_error':type(exc).__name__}
        row={'plan':pin,'result':result,'quality':quality(pin,result)}
        verify_row(row)
        snapshot['rows'].append(row)
        save(path,snapshot)
    snapshot['status']='COMPLETE'
    save(path,snapshot)
    return snapshot


def collect(records):
    expected={(m,f) for m in MODELS for f in FAMILIES}
    identities=[(r['model'],r['family']) for r in records]
    if len(set(identities))!=len(identities) or not set(identities)<=expected:
        raise ValueError('unexpected or duplicate shard')
    found=dict(zip(identities,records))
    rows,unresolved=[],[]
    for model,family in sorted(expected):
        plan=schedule(model,family)
        record=found.get((model,family))
        prefix=record['rows'] if record else []
        if [r['plan'] for r in prefix]!=plan[:len(prefix)]:
            raise ValueError('schedule mismatch')
        if record and (record['status'] not in ('COMPLETE','RUNNING') or
                       record['status']=='COMPLETE' and len(prefix)!=len(plan)):
            raise ValueError('bad shard status')
        for row in prefix:
            verify_row(row)
        rows.extend(prefix)
        unresolved.extend(plan[len(prefix):])
    summary=[]
    for model in MODELS:
        for profile in PROFILES:
            selected=[r for r in rows if (r['plan']['model'],r['plan']['profile'])==(model,profile)]
            summary.append({'model':model,'profile':profile,'planned':6,'recorded':len(selected),
                            'transport_complete':sum(r['result'].get('transport_complete') is True for r in selected),
                            'strict_accepted':sum(r['quality']['accepted'] for r in selected)})
    return {'status':'COMPLETE_SCHEDULE' if not unresolved and all(r['status']=='COMPLETE' for r in records) else 'PARTIAL_SCHEDULE',
            'planned':36,'recorded':len(rows),'unresolved':unresolved,
            'missing_shards':[list(x) for x in sorted(expected-set(found))],
            'transport_complete':sum(r['result'].get('transport_complete') is True for r in rows),
            'summary':summary,'rows':rows}


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='command',required=True)
    run=sub.add_parser('run')
    run.add_argument('model',choices=MODELS)
    run.add_argument('family',choices=FAMILIES)
    run.add_argument('receipt',type=Path)
    agg=sub.add_parser('combine')
    agg.add_argument('directory',type=Path)
    agg.add_argument('output',type=Path)
    args=cli.parse_args()
    if args.command=='run':
        print(json.dumps({k:v for k,v in execute(args.model,args.family,args.receipt).items() if k!='rows'}))
    else:
        data=collect([json.loads(p.read_text()) for p in sorted(args.directory.rglob('coder-receipt.json'))])
        save(args.output,data)
        print(json.dumps({k:v for k,v in data.items() if k!='rows'},indent=2))
        if data['status']!='COMPLETE_SCHEDULE':
            raise SystemExit(2)
