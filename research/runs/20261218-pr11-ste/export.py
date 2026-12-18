from pathlib import Path
import json,subprocess
root=Path(__file__).resolve().parent
runs={}
audit={}
for name in ['.','remaining','last']:
 d=root/name
 current=json.loads(subprocess.check_output(['python3','summarize.py'],cwd=d))
 assert not set(runs).intersection(current)
 runs.update(current)
 (d/'results.json').write_text(json.dumps(current))
 audit.update(json.loads(subprocess.check_output(['python3','audit.py'],cwd=d))['.'])
assert len(runs)==len(audit)==36
(root/'results.json').write_text(json.dumps(runs))
(root/'audit.json').write_text(json.dumps({'.':audit}))
