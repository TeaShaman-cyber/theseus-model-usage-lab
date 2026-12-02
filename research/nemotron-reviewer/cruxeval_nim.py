"""Fixed no-tool numerical output-prediction comparison on NIM."""
import hashlib
import json
import os
from pathlib import Path
import sys

from cruxeval_cpu import fixtures, prompt, score
from family_calibration import exchange, PROFILES
from nim_schema_calibration import run_frozen, readback_frozen
from numerical_readback import verify_row
from numerical_run import stop_reason

MODELS=('super','lightning')
ROOT=Path(__file__).resolve().parents[1]/'runs/20261202-cruxeval-nim'
MANIFEST=ROOT/'manifest.json'
MANIFEST_SHA='86fe26f87f434f0d4d4b8230a85eb1659eef2817fbd1eba458d718d17bc30bf3'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def source(case):
    row=next((r for r in fixtures()[0] if r['id']==case),None)
    if row is None:
        raise ValueError('unknown frozen task')
    return row['code']


def wire(model,case):
    if model not in MODELS:
        raise ValueError('unknown frozen model')
    return json.dumps({**PROFILES[model],
                       'messages':[{'role':'user','content':prompt(case)}],
                       'stream':True,'stream_options':{'include_usage':True},
                       'temperature':1,'top_p':.95}).encode()


def build_plan():
    return [{'id':f"{row['id']}-{model}",'case':row['id'],'model':model,
             'prompt_sha256':digest(prompt(row['id']).encode()),
             'source_sha256':digest(source(row['id']).encode()),
             'wire_sha256':digest(wire(model,row['id']))}
            for row in fixtures()[0] for model in MODELS]


def plan():
    raw=MANIFEST.read_bytes()
    if digest(raw)!=MANIFEST_SHA or json.loads(raw)['requests']!=build_plan():
        raise ValueError('frozen plan mismatch')
    return json.loads(raw)['requests']


def evaluate(pin,raw):
    return score(raw,fixtures()[1][pin['case']],True)


def attempt(root,pin):
    try:
        row=exchange(root/pin['id'],pin['model'],'crux-output:'+pin['case'],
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
