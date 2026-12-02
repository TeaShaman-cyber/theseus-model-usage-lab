"""Fixed no-tool numerical instruction contrast, hosted Nemotron profiles."""
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import os
from pathlib import Path
import sys

from cpu_schema_calibration import task, schedule, FAMILIES
from family_calibration import exchange
from numerical_pairs import wire as baseline_wire
from numerical_run import save, stop_reason

MODELS = ('super', 'lightning')
MANIFEST_SHA = '2a939f05871856bf050c642059d47b2623206ea44c64c27e5fdc32a757888c39'
MANIFEST = Path(__file__).resolve().parents[1] / 'runs/20261202-nim-schema-calibration/manifest.json'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def wire(model, case, arm):
    if model not in MODELS:
        raise ValueError('unsupported model')
    payload = baseline_wire(model, case, 'numbered-text')
    instruction = task(case, arm)
    if arm == 'original':
        return payload
    body = json.loads(payload)
    body['messages'] = [{'role':'user','content':instruction}]
    return json.dumps(body).encode()


def build_plan():
    return [dict(pin, model=model, representation='numbered-text',
                 id=f"{pin['case']}-{pin['arm']}-{model}",
                 wire_sha256=digest(wire(model,pin['case'],pin['arm'])))
            for family in FAMILIES for pin in schedule(family) for model in MODELS]


def plan():
    raw = MANIFEST.read_bytes()
    if digest(raw) != MANIFEST_SHA:
        raise ValueError('frozen manifest changed')
    rows = json.loads(raw)['requests']
    if rows != build_plan():
        raise ValueError('frozen plan mismatch')
    return rows


def verify_plan(rows):
    if rows != plan():
        raise ValueError('noncanonical schema plan')


def attempt(root, pin):
    try:
        row=exchange(root/pin['id'],pin['model'],
                     'numerical-schema:'+pin['arm']+':'+pin['case'],
                     representation='numbered-text')
    except Exception as exc:
        row={'http':None,'completed':False,'execution_error':type(exc).__name__}
    return {'plan':pin,'result':row}


def run(root):
    rows=plan()
    verify_plan(rows)
    return run_frozen(root, rows, attempt, digest(MANIFEST.read_bytes()))


def run_frozen(root, rows, invoke, manifest_sha, *, stop=stop_reason):
    root.mkdir(mode=0o700)
    snapshot={'status':'RUNNING','planned':len(rows),'rows':[],
              'stop_reason':None,'concurrency':2,'manifest_sha256':manifest_sha}
    save(root,snapshot)
    order={pin['id']:i for i,pin in enumerate(rows)}
    with ThreadPoolExecutor(max_workers=2) as pool:
        for i in range(0,len(rows),2):
            futures=[pool.submit(invoke,root,pin) for pin in rows[i:i+2]]
            for future in as_completed(futures):
                item=future.result()
                snapshot['rows'].append(item)
                snapshot['rows'].sort(key=lambda row:order[row['plan']['id']])
                reason=stop(item['result'])
                if reason and snapshot['stop_reason'] is None:
                    snapshot['stop_reason']=reason
                save(root,snapshot)
                print(len(snapshot['rows']),snapshot['status'],flush=True)
            if snapshot['stop_reason']:
                snapshot['status']='STOPPED'
                save(root,snapshot)
                return snapshot
    snapshot['status']='COMPLETE'
    save(root,snapshot)
    return snapshot


def readback(root):
    from numerical_readback import verify_row
    return readback_frozen(root, plan(), digest(MANIFEST.read_bytes()), verify_row)


def readback_frozen(root, rows, manifest_sha, verify):
    snapshot=json.loads((root/'result.json').read_text())
    if snapshot['manifest_sha256'] != manifest_sha or snapshot['planned']!=len(rows):
        raise ValueError('manifest mismatch')
    known={r['id']:r for r in rows}
    seen=set()
    verified=[]
    recovered=[]
    for item in snapshot['rows']:
        pin=item['plan']
        if pin!=known.get(pin['id']) or pin['id'] in seen:
            raise ValueError('invalid receipt identity')
        seen.add(pin['id'])
        verified.append(verify(root,item))
    for pin in rows:
        path=root/pin['id']/'result.json'
        if pin['id'] not in seen and path.is_file():
            try:
                row=json.loads(path.read_text())
            except json.JSONDecodeError:
                if snapshot['status']=='RUNNING':
                    continue
                raise
            verified.append(verify(root,{'plan':pin,'result':row}))
            recovered.append(pin['id'])
            seen.add(pin['id'])
    if snapshot['status']=='COMPLETE' and len(snapshot['rows'])!=len(rows):
        raise ValueError('incomplete terminal plan')
    return {'status':snapshot['status'],'planned':len(rows),'rows':verified,
            'recovered':recovered,'unresolved':[r['id'] for r in rows if r['id'] not in seen],
            'stop_reason':snapshot['stop_reason'],'manifest_sha256':snapshot['manifest_sha256']}


if __name__=='__main__':
    if len(sys.argv)!=3 or sys.argv[1] not in ('--live','--readback'):
        raise SystemExit('explicit --live or --readback and run directory required')
    os.umask(0o077)
    root=Path(sys.argv[2])
    if sys.argv[1]=='--live':
        run(root)
    else:
        print(json.dumps(readback(root),sort_keys=True,indent=2))
