"""Finite Qwen specialization/decoding contrast, same numerical task contract."""
import argparse
import hashlib
import json
from pathlib import Path
from cpu_quality import QualityHandler, wire_payload, run_prompt
from cpu_schema_calibration import task, schedule, FAMILIES, quality, save

MODELS=('qwen','coder05','coder15')
PROFILES=('greedy','author')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def payload(native,model,profile):
    if model not in MODELS or profile not in PROFILES:
        raise ValueError('unknown model or profile')
    base=wire_payload(native)
    if profile=='greedy':
        return base
    body=json.loads(base)
    body.update(temperature=.7,top_p=.8,top_k=20,min_p=0,
                repeat_penalty=1.05 if model=='coder05' else 1.1)
    return json.dumps(body).encode()


def plan(model,profile,family):
    rows=[]
    for pin in schedule(family):
        native=json.dumps({'messages':[{'role':'user','content':task(pin['case'],pin['arm'])}]}).encode()
        rows.append(dict(pin,wire_sha256=digest(payload(native,model,profile))))
    return rows


def handler_for(model,profile):
    class ProfileHandler(QualityHandler):
        def provider_payload(self,native):
            return payload(native,model,profile)
    return ProfileHandler


def execute(model,profile,family,path):
    pins=plan(model,profile,family)
    snapshot={'model':model,'profile':profile,'family':family,'status':'RUNNING','rows':[]}
    with path.open('x') as out:
        json.dump(snapshot,out)
    for pin in pins:
        try:
            result=run_prompt(None,task(pin['case'],pin['arm']),'direct',handler=handler_for(model,profile))
        except Exception as exc:
            result={'prompt_sha256':pin['prompt_sha256'],'raw':'','transport_complete':False,
                    'execution_error':type(exc).__name__}
        snapshot['rows'].append({'plan':pin,'result':result,'quality':quality(pin,result)})
        verify(snapshot)
        save(path,snapshot)
    snapshot['status']='COMPLETE'
    verify(snapshot)
    save(path,snapshot)
    return snapshot


def verify(snapshot):
    expected=plan(snapshot['model'],snapshot['profile'],snapshot['family'])
    rows=snapshot['rows']
    if snapshot['status'] not in ('RUNNING','COMPLETE') or [r['plan'] for r in rows]!=expected[:len(rows)]:
        raise ValueError('schedule mismatch')
    if snapshot['status']=='COMPLETE' and len(rows)!=len(expected):
        raise ValueError('missing rows')
    for item in rows:
        pin,result=item['plan'],item['result']
        if pin['prompt_sha256']!=result.get('prompt_sha256') or item['quality']!=quality(pin,result):
            raise ValueError('receipt replay mismatch')
        actual=result.get('request_sha256')
        if (actual is not None or result.get('transport_complete')) and actual!=pin['wire_sha256']:
            raise ValueError('wire mismatch')
    return snapshot


def collect(records):
    expected={(m,p,f) for m in MODELS for p in PROFILES for f in FAMILIES}
    identities=[(r['model'],r['profile'],r['family']) for r in records]
    if len(set(identities))!=len(identities) or not set(identities)<=expected:
        raise ValueError('duplicate or unknown shard')
    found={k:verify(r) for k,r in zip(identities,records)}
    rows,unresolved=[],[]
    for model,profile,family in sorted(expected):
        shard=found.get((model,profile,family))
        prefix=shard['rows'] if shard else []
        identity=dict(model=model,profile=profile,family=family)
        rows.extend(dict(r,**identity) for r in prefix)
        unresolved.extend(dict(plan=p,status='UNRESOLVED_ADMISSION',**identity)
                          for p in plan(model,profile,family)[len(prefix):])
    summary=[]
    for model in MODELS:
        for profile in PROFILES:
            for arm in ('original','typed'):
                sub=[r for r in rows if (r['model'],r['profile'],r['plan']['arm'])==(model,profile,arm)]
                summary.append(dict(model=model,profile=profile,arm=arm,planned=6,recorded=len(sub),
                                    transport_complete=sum(r['result'].get('transport_complete') is True for r in sub),
                                    strict_accepted=sum(r['quality']['accepted'] for r in sub)))
    complete=not unresolved and all(r['status']=='COMPLETE' for r in records)
    return dict(status='COMPLETE_SCHEDULE' if complete else 'PARTIAL_SCHEDULE',planned=72,recorded=len(rows),
                unresolved=unresolved,missing_shards=[list(k) for k in sorted(expected-set(found))],
                summary=summary,rows=rows)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='command',required=True)
    run=sub.add_parser('run')
    run.add_argument('model',choices=MODELS)
    run.add_argument('profile',choices=PROFILES)
    run.add_argument('family',choices=FAMILIES)
    run.add_argument('receipt',type=Path)
    agg=sub.add_parser('combine')
    agg.add_argument('directory',type=Path)
    agg.add_argument('output',type=Path)
    args=cli.parse_args()
    if args.command=='run':
        r=execute(args.model,args.profile,args.family,args.receipt)
    else:
        r=collect([json.loads(p.read_text()) for p in sorted(args.directory.rglob('coder-receipt.json'))])
        save(args.output,r)
    print(json.dumps({k:v for k,v in r.items() if k!='rows'},indent=2))
    if args.command=='combine' and r['status']!='COMPLETE_SCHEDULE':
        raise SystemExit(2)
