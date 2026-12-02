"""One fixed numerical calibration on the documented GLM NIM trial profile."""
import hashlib
import json
import os
from pathlib import Path
import sys

from cpu_schema_calibration import task, schedule, FAMILIES
from family_calibration import exchange
from numerical_pairs import packet
from numerical_run import save, stop_reason
from numerical_readback import verify_row

MODEL = 'z-ai/glm-5.3-flash'
MANIFEST = Path(__file__).resolve().parents[1] / 'runs/20261202-glm-schema-calibration/manifest.json'
MANIFEST_SHA = 'cc2ccdc59ce9b2eae7347da608b531bdaf40564b8c302b5f1cefa457c7ecd802'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def wire(case, arm):
    return json.dumps({'model':MODEL,'max_tokens':16384,'temperature':.5,
                       'top_p':1,'seed':0,'stream':True,
                       'messages':[{'role':'user','content':task(case,arm)}]}).encode()


def build_plan():
    return [dict(pin,model='glm-flash',representation='numbered-text',
                 id=f"{pin['case']}-{pin['arm']}-glm-flash",
                 wire_sha256=digest(wire(pin['case'],pin['arm'])))
            for family in FAMILIES for pin in schedule(family)]


def plan():
    raw=MANIFEST.read_bytes()
    if digest(raw)!=MANIFEST_SHA or json.loads(raw)['requests']!=build_plan():
        raise ValueError('frozen plan mismatch')
    return json.loads(raw)['requests']


def run(root):
    rows=plan()
    root.mkdir(mode=0o700)
    snap={'status':'RUNNING','planned':len(rows),'rows':[],
          'stop_reason':None,'concurrency':1,'manifest_sha256':MANIFEST_SHA}
    save(root,snap)
    for pin in rows:
        try:
            row=exchange(root/pin['id'],pin['model'],
                         'glm-schema:'+pin['arm']+':'+pin['case'],
                         representation='numbered-text')
        except Exception as exc:
            row={'http':None,'completed':False,'execution_error':type(exc).__name__}
        snap['rows'].append({'plan':pin,'result':row})
        reason=stop_reason(row)
        if not reason and row.get('transport_error'):
            reason='transport_error'
        if reason:
            snap.update(status='STOPPED',stop_reason=reason)
        save(root,snap)
        print(len(snap['rows']),snap['status'],flush=True)
        if reason:
            return snap
    snap['status']='COMPLETE'
    save(root,snap)
    return snap


def readback(root):
    snap=json.loads((root/'result.json').read_text())
    rows=plan()
    if snap['manifest_sha256']!=MANIFEST_SHA or snap['planned']!=len(rows):
        raise ValueError('manifest mismatch')
    recorded=snap['rows']
    if [r['plan'] for r in recorded]!=rows[:len(recorded)]:
        raise ValueError('schedule mismatch')
    verified=[verify_row(root,r) for r in recorded]
    recovered=[]
    if len(recorded)<len(rows):
        pin=rows[len(recorded)]
        path=root/pin['id']/'result.json'
        if path.is_file():
            try:
                row=json.loads(path.read_text())
            except json.JSONDecodeError:
                if snap['status']!='RUNNING':
                    raise
            else:
                verified.append(verify_row(root,{'plan':pin,'result':row}))
                recovered.append(pin['id'])
    if snap['status']=='COMPLETE' and len(recorded)!=len(rows):
        raise ValueError('incomplete terminal plan')
    return {'status':snap['status'],'planned':len(rows),'rows':verified,
            'recovered':recovered,'unresolved':[r['id'] for r in rows[len(verified):]],
            'stop_reason':snap['stop_reason'],'manifest_sha256':MANIFEST_SHA}


if __name__=='__main__':
    if len(sys.argv)!=3 or sys.argv[1] not in ('--live','--readback'):
        raise SystemExit('explicit --live or --readback and run directory required')
    os.umask(0o077)
    root=Path(sys.argv[2])
    if sys.argv[1]=='--live':
        run(root)
    else:
        print(json.dumps(readback(root),sort_keys=True,indent=2))
