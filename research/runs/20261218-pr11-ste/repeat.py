from pathlib import Path
import json,shutil
root=Path(__file__).resolve().parent
p=json.loads((root/'plan.json').read_bytes())
d=root/'repeat'
d.mkdir()
for name in ['source','harness','prepare.py','run.py','summarize.py','audit.py']:
    (d/name).symlink_to(root/name) if name in ['source','harness'] else shutil.copyfile(root/name,d/name)
p['order']=[]
for i,arm in enumerate(['O0','S0','S0','O0']):
    tag=arm+str(i)
    p['order'].append(['new',tag])
    for key in ['assignments','assignment_sha256']:p[key][tag]=p[key][arm]
(d/'plan.json').write_text(json.dumps(p,indent=2))
