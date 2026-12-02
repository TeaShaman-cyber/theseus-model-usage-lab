"""Finite local-CPU calibration of explicit JSON field types (#34)."""
import argparse
import hashlib
import json
from pathlib import Path

from cpu_quality import assess, run_prompt
from numerical_pairs import CASES, packet, prompt

MODELS = ('phi4', 'qwen')
FAMILIES = ('coverage', 'median', 'allocation')
ARMS = ('original', 'typed')
ADDENDUM = ('The line value must be a JSON integer, not a string or a copied line label. '
            'The findings field must always be a JSON array, including [] for UNKNOWN.')


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def task(case, arm):
    base = prompt(case, 'numbered-text')
    if arm == 'original':
        return base
    if arm != 'typed' or base.count('No tools.\n') != 1:
        raise ValueError('unknown instruction or changed baseline')
    return base.replace('No tools.\n', 'No tools.\n' + ADDENDUM + '\n', 1)


def schedule(family):
    if family not in FAMILIES:
        raise ValueError('unknown family')
    rows = []
    for i, case in enumerate(c for c in CASES if c.startswith(family + '-')):
        order = ARMS if (FAMILIES.index(family) + i) % 2 == 0 else ARMS[::-1]
        for arm in order:
            rows.append({'case':case,'arm':arm,'prompt_sha256':digest(task(case, arm)),
                         'source_sha256':packet(case)['segments'][0]['source_sha256']})
    return rows


def quality(pin, result):
    return assess(result.get('raw', ''), packet(pin['case'])['segments'][0]['text'],
                  result.get('transport_complete') is True)


def save(path, data):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, sort_keys=True, indent=2) + '\n')
    tmp.replace(path)


def execute(model, family, path):
    if model not in MODELS:
        raise ValueError('unknown model')
    plan = schedule(family)
    snapshot = {'model':model,'family':family,'status':'RUNNING','rows':[]}
    with path.open('x') as out:
        json.dump(snapshot, out)
    for pin in plan:
        try:
            result = run_prompt(None, task(pin['case'],pin['arm']), 'direct')
        except Exception as exc:
            result = {'prompt_sha256':pin['prompt_sha256'], 'raw':'',
                      'transport_complete':False,'execution_error':type(exc).__name__}
        if result.get('prompt_sha256') != pin['prompt_sha256']:
            raise ValueError('delivered prompt identity mismatch')
        snapshot['rows'].append({'plan':pin,'result':result,'quality':quality(pin,result)})
        save(path, snapshot)
    snapshot['status']='COMPLETE'
    verify(snapshot)
    save(path,snapshot)
    return snapshot


def verify(snapshot, *, allow_partial=False):
    if snapshot['model'] not in MODELS or snapshot['status'] not in ('RUNNING','COMPLETE'):
        raise ValueError('invalid shard identity or terminal state')
    rows = snapshot['rows']
    plan = schedule(snapshot['family'])
    if [r['plan'] for r in rows] != plan[:len(rows)]:
        raise ValueError('schedule mismatch')
    if snapshot['status']=='COMPLETE':
        if len(rows)!=len(plan):
            raise ValueError('incomplete terminal shard')
    elif not allow_partial:
        raise ValueError('nonterminal shard')
    for row in rows:
        pin, result = row['plan'], row['result']
        if result.get('prompt_sha256') != pin['prompt_sha256'] or row['quality'] != quality(pin,result):
            raise ValueError('row replay mismatch')
    return snapshot


def collect(records):
    expected = {(m,f) for m in MODELS for f in FAMILIES}
    identities = [(r['model'],r['family']) for r in records]
    if len(identities)!=len(set(identities)) or not set(identities)<=expected:
        raise ValueError('unexpected or duplicate shard')
    found = {(r['model'],r['family']):verify(r,allow_partial=True) for r in records}
    rows, unresolved = [], []
    for model,family in sorted(expected):
        shard = found.get((model,family))
        prefix = shard['rows'] if shard else []
        rows.extend(dict(r,model=model,family=family) for r in prefix)
        unresolved.extend(dict(plan=p,model=model,family=family,
                               status='UNRESOLVED_ADMISSION') for p in schedule(family)[len(prefix):])
    summary = []
    for model in MODELS:
        for arm in ARMS:
            selected = [r for r in rows if r['model']==model and r['plan']['arm']==arm]
            summary.append({'model':model,'arm':arm,'planned':6,'recorded':len(selected),
                            'transport_complete':sum(r['result'].get('transport_complete') is True for r in selected),
                            'strict_accepted':sum(r['quality']['accepted'] for r in selected)})
    complete = not unresolved and all(r['status']=='COMPLETE' for r in records)
    return {'status':'COMPLETE_SCHEDULE' if complete else 'PARTIAL_SCHEDULE',
            'planned':24,'recorded':len(rows),'unresolved':unresolved,
            'missing_shards':[list(x) for x in sorted(expected-set(found))],
            'transport_complete':sum(r['result'].get('transport_complete') is True for r in rows),
            'summary':summary,'rows':rows}


def combine(records):
    result = collect(records)
    if result['status']!='COMPLETE_SCHEDULE':
        raise ValueError('missing or nonterminal shard')
    return result


if __name__ == '__main__':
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
        receipts=sorted(args.directory.rglob('schema-receipt.json'))
        data=collect([json.loads(p.read_text()) for p in receipts])
        save(args.output,data)
        print(json.dumps({k:v for k,v in data.items() if k!='rows'},indent=2))
        if data['status']!='COMPLETE_SCHEDULE':
            raise SystemExit(2)
