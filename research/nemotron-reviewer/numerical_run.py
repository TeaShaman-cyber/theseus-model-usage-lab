"""Counterbalanced live calibration using only the pre-registered numerical inputs."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import sys

from family_calibration import exchange
from numerical_pairs import CASES, packet, prompt, wire

MODELS = ('super', 'lightning')
REPRESENTATIONS = ('numbered-json', 'numbered-text')
MANIFEST = Path(__file__).resolve().parents[1] / 'runs/20261202-numerical-review-corpus/manifest.json'
MANIFEST_SHA = '46ca905da7e9e83f7e4fb0334a8a425c784d1296bff8bcebef00f507b71738d2'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def plan():
    raw = MANIFEST.read_bytes()
    if digest(raw) != MANIFEST_SHA:
        raise ValueError('frozen manifest changed')
    manifest = json.loads(raw)
    expected = {(r['model'], r['case'], r['representation']): r for r in manifest['requests']}
    rows = []
    for repeat in (1, 2):
        for i, case in enumerate(CASES):
            order = REPRESENTATIONS if (i + repeat) % 2 else REPRESENTATIONS[::-1]
            for representation in order:
                for model in MODELS:
                    rows.append({**expected[model, case, representation], 'repeat': repeat,
                                 'id': f'r{repeat}-{case}-{representation}-{model}'})
    return rows


def verify_plan(rows):
    if rows != plan():
        raise ValueError('noncanonical experiment plan')
    for row in rows:
        model, case, representation = (row[k] for k in ('model', 'case', 'representation'))
        if (digest(wire(model, case, representation)) != row['wire_sha256']
                or digest(prompt(case, representation).encode()) != row['prompt_sha256']
                or packet(case)['segments'][0]['source_sha256'] != row['source_sha256']):
            raise ValueError('frozen request mismatch')


def stop_reason(row):
    if any((row.get(k) or 0) > 0 for k in ('cost', 'estimated_cost')):
        return 'positive_cost'
    if row.get('http') != 200:
        return 'provider_http_' + str(row.get('http'))
    return None


def attempt(root, row):
    try:
        result = exchange(root / row['id'], row['model'], 'numerical:' + row['case'],
                          representation=row['representation'])
    except Exception as exc:
        # Keep an uncertain admission distinct; do not retry an interrupted attempt.
        result = {'http': None, 'completed': False, 'execution_error': type(exc).__name__}
    return {'plan': row, 'result': result}


def save(root, result):
    tmp = root / 'result.tmp'
    tmp.write_text(json.dumps(result, sort_keys=True, indent=2) + '\n')
    tmp.replace(root / 'result.json')


def run(root):
    rows = plan()
    verify_plan(rows)
    root.mkdir(mode=0o700)
    result = {'status': 'RUNNING', 'planned': len(rows), 'rows': [], 'stop_reason': None,
              'concurrency': 2, 'manifest_sha256': MANIFEST_SHA}
    save(root, result)
    with ThreadPoolExecutor(max_workers=2) as pool:
        for i in range(0, len(rows), 2):
            # One request per model, no next pair admitted until both settle.
            pair = list(pool.map(lambda row: attempt(root, row), rows[i:i + 2]))
            result['rows'].extend(pair)
            reasons = [reason for item in pair if (reason := stop_reason(item['result']))]
            if reasons:
                result.update(status='STOPPED', stop_reason=reasons[0])
            save(root, result)
            print(len(result['rows']), result['status'], flush=True)
            if reasons:
                return result
    result['status'] = 'COMPLETE'
    save(root, result)
    return result


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] != '--live':
        raise SystemExit('explicit --live and new private run directory required')
    os.umask(0o077)
    run(Path(sys.argv[2]))
