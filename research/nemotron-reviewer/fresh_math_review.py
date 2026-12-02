"""Fixed local mathematical review pairs."""
import json
import os
from pathlib import Path
import sys

from cpu_quality import assess
from family_calibration import exchange, PROFILES
from nim_schema_calibration import run_frozen, readback_frozen
from numerical_readback import verify_row
from numerical_run import stop_reason

ROOT = Path(__file__).resolve().parents[1] / 'runs/20261203-fresh-math-review'
MANIFEST_SHA = 'c638f4e348acfe6be4287a0962b777c63085f10c6e6a7cf8450cd242384ed1f1'
MODELS = ('super', 'lightning')
from quixbugs_review import digest, render_row


def fixtures():
    manifest=json.loads((ROOT/'manifest.json').read_bytes())
    for name,sha in manifest['files'].items():
        if digest((ROOT/name).read_bytes())!=sha:
            raise ValueError('fixture hash mismatch: '+name)
    rows=json.loads((ROOT/'cases.json').read_bytes())
    gold=json.loads((ROOT/'gold.json').read_bytes())
    if len(rows)!=12 or len(gold)!=12 or {r['id'] for r in rows}!=set(gold):
        raise ValueError('case identity mismatch')
    return rows,gold


def fixture(case):
    row=next((r for r in fixtures()[0] if r['id']==case),None)
    if row is None:
        raise ValueError('unknown frozen case')
    return row


def source(case):
    return fixture(case)['code']


def prompt(case):
    return render_row(fixture(case))


def wire(model,case):
    if model not in MODELS:
        raise ValueError('unknown frozen model')
    return json.dumps({**PROFILES[model],'messages':[{'role':'user','content':prompt(case)}],
                       'stream':True,'stream_options':{'include_usage':True},
                       'temperature':1,'top_p':.95,'response_format':{'type':'json_object'}}).encode()


def build_plan():
    return [{'id':f"{row['id']}-{model}",'case':row['id'],'model':model,
             'prompt_sha256':digest(prompt(row['id']).encode()),
             'source_sha256':digest(row['code'].encode()),
             'wire_sha256':digest(wire(model,row['id']))}
            for row in fixtures()[0] for model in MODELS]


def plan():
    raw=(ROOT/'manifest.json').read_bytes()
    if digest(raw)!=MANIFEST_SHA:
        raise ValueError('frozen manifest changed')
    rows=json.loads(raw)['requests']
    if rows!=build_plan():
        raise ValueError('frozen request mismatch')
    return rows


def evaluate(pin,raw):
    return assess(raw,source(pin['case']),True)


def attempt(root,pin):
    try:
        row=exchange(root/pin['id'],pin['model'],'fresh-math:'+pin['case'],
                     representation='numbered-text')
    except Exception as exc:
        row={'http':None,'completed':False,'execution_error':type(exc).__name__}
    return {'plan':pin,'result':row}


def stop(row):
    return stop_reason(row) or ('transport_error' if row.get('transport_error') else None)


def run(root):
    return run_frozen(root,plan(),attempt,MANIFEST_SHA,stop=stop)


def verify(root,item):
    result=verify_row(root,item,evaluate=evaluate)
    if result['completed']:
        final=json.loads((root/item['plan']['id']/'provider-final.json').read_bytes())
        raw=final['final_content']
        if digest(raw.encode())!=result['final_sha256']:
            raise ValueError('final answer hash mismatch')
        result['answer']=raw
    return result


def readback(root):
    return readback_frozen(root,plan(),MANIFEST_SHA,verify)


if __name__=='__main__':
    if len(sys.argv)!=3 or sys.argv[1] not in ('--live','--readback'):
        raise SystemExit('explicit --live or --readback and run directory required')
    os.umask(0o077)
    root=Path(sys.argv[2])
    if sys.argv[1]=='--live':
        run(root)
    else:
        print(json.dumps(readback(root),sort_keys=True,indent=2))
