"""Freeze six unique no-tool packets; never admit or dispatch a request."""
import hashlib
import json
from pathlib import Path
from corpus import cases, packet, sha

ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent/'20261204-shape-terminal-control'
ORDER=(('mean-5','J'),('mean-4','I'),('mean-4','J'),('columns-3','J'),('columns-3','I'),('columns-4','J'))


def build():
    base_raw=(BASE/'plan.json').read_bytes()
    base=json.loads(base_raw)
    template=(BASE/'probe.py').read_text()
    base_hash=hashlib.sha256(base_raw).hexdigest()
    if template.count(base_hash)!=1:
        raise ValueError('baseline template pin mismatch')
    source={c['id']:c for c in cases()}
    result=[]
    for key,arm in ORDER:
        c=source[key]
        label=key if arm=='J' else c['family']+'-underdetermined'
        ident=label+'-'+arm
        wire=dict(base['request']['wire'])
        prompt=packet(c,arm)
        wire['messages']=[{'role':'user','content':prompt}]
        req=dict(id=ident,case=label,arm=arm,profile='super-high',source_sha256=sha(c['target']),prompt_sha256=sha(prompt),wire_sha256=sha(json.dumps(wire,ensure_ascii=False,separators=(',',':'))),wire=wire)
        plan=dict(status='FROZEN_BEFORE_INFERENCE',request=req,transport=base['transport'],prior_plan_sha256=base_hash,scope='Authored benign producer-shape discrimination. One unique packet per slot. No tools, retries or paid fallback.')
        raw=json.dumps(plan,ensure_ascii=False,indent=2)+'\n'
        pin=sha(raw)
        result.append((dict(id=ident,plan_sha256=pin,wire_sha256=req['wire_sha256'],prompt_sha256=req['prompt_sha256']),raw,template.replace(base_hash,pin)))
    return result


def main():
    rows=build()
    schedule=dict(status='FROZEN_BEFORE_INFERENCE',order=[r[0] for r in rows],max_attempts=6,stop='Stop on missing or incomplete terminal transport; record schema-invalid responses without repair or retry. Subsequent independent slots require separate admission after readback.',interpretation='I is one unique underdetermined prompt per family, not two observations. J is evaluated for detection on expanded producer and abstention on matching producer.')
    with (ROOT/'schedule.json').open('x') as out:
        json.dump(schedule,out,indent=2);out.write('\n')
    for meta,raw,script in rows:
        d=ROOT/'slots'/meta['id'];d.mkdir(parents=True)
        (d/'plan.json').write_text(raw)
        (d/'probe.py').write_text(script)


if __name__=='__main__':
    main()
