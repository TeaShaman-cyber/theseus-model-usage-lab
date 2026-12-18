"""Generate independent follow-ups in scratch after checking the base series."""
from pathlib import Path
import json,shutil
D=Path(__file__).resolve().parent
plan=json.loads((D/'plan.json').read_bytes())
capped=[]
for model,arm in plan['order']:
    receipt=json.loads((D/'data'/f'{model}-{arm}'/'result.json').read_bytes())
    assert receipt['billing_verified'] and receipt['cost_usd']==0 and receipt['wire_verified'] and receipt['source_unchanged']
    if receipt['status']!='COMPLETED':
        assert receipt['stop_reason']=='request_budget_exhausted'
        assert all(t['delivery']=='WRITTEN' and t['stream_done'] and t['http']==200 for t in receipt['turns'])
        capped.append([model,arm])
for label,order,limit in [('budget',capped,24),('max_glm',[['glm','B']],12)]:
    folder=D/label
    folder.mkdir()
    for name in ['prepare.py','summarize.py','continue_series.py']:
        shutil.copyfile(D/name,folder/name)
    shutil.copytree(D/'harness',folder/'harness',ignore=shutil.ignore_patterns('__pycache__'))
    (folder/'source').symlink_to(D/'source',target_is_directory=True)
    (folder/'plan.json').write_text(json.dumps(dict(plan,order=order,max_requests=limit),indent=2))
    if label=='max_glm':
        # Keep DSH's high preset and map only the downstream GLM effort to max.
        relay=folder/'harness/repository_relay.py'
        target='body["messages"] = nanogpt_messages(body["messages"])'
        assert relay.read_text().count(target)==1
        relay.write_text(relay.read_text().replace(target,target+'\n                assert body["model"]==GLM_MODEL and body["reasoning_effort"]=="high"\n                body["reasoning_effort"]="max"'))
        s=folder/'summarize.py'
        s.write_text(s.read_text().replace("'high' if key","'max' if key"))
    print(label,order)
