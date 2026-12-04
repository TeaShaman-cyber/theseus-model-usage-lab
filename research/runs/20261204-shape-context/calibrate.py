"""Offline comparison with frozen arm I; never dispatches inference."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from shape_context import shapes

BASE = Path(__file__).resolve().parent.parent / '20261204-compact-ranking-context'
PLAN_SHA = 'fcf51411c80d80230a1e867050da9a6e5e334c37fdf3efd451d3243985e401c5'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def calibrate(repo):
    raw_plan = (BASE / 'plan.json').read_bytes()
    if sha(raw_plan) != PLAN_SHA:
        raise ValueError('baseline identity mismatch')
    plan = json.loads(raw_plan)
    prompt = plan['request']['wire']['messages'][0]['content']
    if sha(prompt.encode()) != plan['request']['prompt_sha256']:
        raise ValueError('baseline prompt mismatch')
    rev = plan['retrieval']['revision']
    records = []
    segments = plan['retrieval']['segments']
    for seg in segments:
        raw = subprocess.check_output(['git', '-C', repo, 'show', rev + ':' + seg['path']])
        if sha(raw) != seg['source_sha256']:
            raise ValueError('source identity mismatch')
        for record in shapes(raw, seg['ranges']):
            records.append(dict(path=seg['path'], source_sha256=seg['source_sha256'], **record))
    lines = ['\n\nStatic literal declaration shape hints (syntactic name overlap only; not runtime binding or value proof).']
    for row in records:
        start, end = row['declaration']
        lines.append(f"{row['path']}:{start}-{end}: {row['name']} is a literal {row['kind']} with {row['items']} items; row arities={row['row_arities']}; name load lines={row['uses']}.")
    appendix = '\n'.join(lines) if records else ''
    candidate = prompt + appendix
    return dict(status='OFFLINE_ONLY', revision=rev, base_plan_sha256=PLAN_SHA,
                source_bytes=sum(s['source_bytes'] for s in segments),
                retained_source_bytes=sum(s['retained_source_bytes'] for s in segments),
                baseline_prompt_bytes=len(prompt.encode()), appendix_bytes=len(appendix.encode()),
                candidate_prompt_bytes=len(candidate.encode()), candidate_prompt_sha256=sha(candidate.encode()),
                records=records, appendix=appendix)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('repository')
    args = parser.parse_args()
    print(json.dumps(calibrate(args.repository), indent=2, ensure_ascii=False))
