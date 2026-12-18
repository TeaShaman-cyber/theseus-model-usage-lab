"""Report API-side interruption information and delivered tool counts, without message text."""
import json
from pathlib import Path
out={}
for name in ['.','remaining','last','repeat']:
    for d in (Path(name)/'data').iterdir():
        if not (d/'result.json').exists():
            continue
        r=json.load(open(d/'result.json'))
        key=d.name
        counts={}
        timeouts=[]
        for p in (d/'turns').glob('*/wire-terminal.json'):
            x=json.load(open(p))
            if x.get("network_timeout_kind"):
                timeouts.append(x["network_timeout_kind"])
        out[key]=dict(timeouts=timeouts,seconds=r["seconds"],delivery=[t["delivery"] for t in r["turns"]],done=[t["stream_done"] for t in r["turns"]])
Path('transport.json').write_text(json.dumps(out,indent=2))
