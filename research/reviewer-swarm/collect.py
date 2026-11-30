"""Build an advisory handoff, preserving missing and incomplete workers."""
import json
import sys
from pathlib import Path
from swarm import ROOT, compact


def collect(directory, source):
    expected = json.loads((ROOT/'workers.json').read_text())
    taskset = json.loads((ROOT/'tasks.json').read_text())
    rows = []
    for path in sorted(directory.glob('swarm-*/result.json')):
        row = json.loads(path.read_text())
        if (row['source_sha'], row['target'], row['target_head']) != (source, taskset['target'], taskset['head']):
            raise ValueError('receipt identity mismatch')
        rows.append(row)
    return {'target':taskset['target'],'target_head':taskset['head'],'source_sha':source,
            **compact(expected, rows)}


if __name__=='__main__':
    print(json.dumps(collect(Path(sys.argv[1]),sys.argv[2]),indent=2))
