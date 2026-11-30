"""Historical 1F916 survivor calibration: exact source, data-only proposals."""
import hashlib
import itertools
import json
import random
import tempfile
import types
import urllib.request
from pathlib import Path

SOURCE = '2a8cd41a194c00841e367919ce8449f9e0814119'
BLOB = 'eed04f7c5a82ea9e074069519eaa9c0eeb41ebd5'
SOURCE_SHA256 = 'c6ff14c48bf413a159fbbb99439fefc7b8ce995817de7777c3e9413faab90540'
REPO = 'TeaShaman-cyber/theseus-1f916-client'
RECOVERY = ('none', 'valid', 'wrong_kind', 'scalar')
# Reconstructed from the exact historical descriptions in client issue #22.
# Native-selector identity is distinct from behavioral replay of these patches.
PATCHES = {
    'guard-type': ('not isinstance(recovery, dict) or recovery.get',
                   'not isinstance(recovery, dict) and recovery.get', 'validate', 56),
    'guard-kind': ('recovery.get("kind") != "legacy_pending_ack"',
                   'recovery.get("kind") == "legacy_pending_ack"', 'validate', 61),
    'conflict': ('raw["pending_ack"] is not None or raw["banked_reads"]',
                 'raw["pending_ack"] is not None and raw["banked_reads"]', 'validate', 95),
    'ackable': ('cursor is None or not state.get("banked_reads")',
                'cursor is None and not state.get("banked_reads")', 'ackable', 14),
}


def fetch_source():
    url = f'https://raw.githubusercontent.com/{REPO}/{SOURCE}/forum_state.py'
    with urllib.request.urlopen(url, timeout=20) as stream:
        data = stream.read(65537)
    if len(data) > 65536 or hashlib.sha256(data).hexdigest() != SOURCE_SHA256:
        raise ValueError('historical source identity mismatch')
    return data.decode()


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError('mutation site must be unique')
    return source.replace(old, new, 1)


def candidates(output, finish):
    if finish != 'stop' or not isinstance(output, str) or len(output) > 4096:
        raise ValueError('incomplete candidate')
    rows = json.loads(output)
    if not isinstance(rows, list) or len(rows) > 4:
        raise ValueError('candidate budget exceeded')
    result = []
    for row in rows:
        if (not isinstance(row, list) or len(row) != 3 or row[0] not in RECOVERY
                or type(row[1]) is not bool or type(row[2]) is not bool):
            raise ValueError('invalid input tuple')
        if tuple(row) not in result:
            result.append(tuple(row))
    return result


def enumerate_inputs():
    grid = list(itertools.product(RECOVERY, (False, True), (False, True)))
    random.Random(7).shuffle(grid)
    return grid


def make_state(row):
    recovery, pending, banked = row
    cursor = {'version': 1, 'timestamp': 100, 'comments': 10, 'mentions': 20, 'seal': 'fixture'}
    values = {'none': None, 'valid': {'kind': 'legacy_pending_ack', 'cursor': cursor},
              'wrong_kind': {'kind': 'unknown', 'cursor': cursor}, 'scalar': 7}
    return {'schema_version': 1, 'created_at_ms': 1000, 'updated_at_ms': 1000,
            'pending_ack': cursor if pending else None,
            'banked_reads': [{'banked_at_ms': 1000, 'ack_cursor': cursor, 'since_last_visit': {}}] if banked else [],
            'recovery': values[recovery]}


def module(source):
    mod = types.ModuleType('historical_state')
    exec(compile(source, 'pinned-forum_state.py', 'exec'), mod.__dict__)
    return mod


def observe(mod, mode, row):
    state = make_state(row)
    try:
        if mode == 'validate':
            value = mod._validate_state(state)
        else:
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory)/'state.json'
                path.write_text(json.dumps(state))
                value = mod.ackable_cursor(path)
        return {'return': value}
    except Exception as exc:
        return {'exception': type(exc).__name__}


def paired(original, changed, mode, rows):
    a, b = module(original), module(changed)
    results = []
    for row in rows:
        before, after = observe(a, mode, row), observe(b, mode, row)
        results.append({'input': row, 'before': before, 'after': after, 'different': before != after})
    return results


def prompt(role, original):
    old, new, mode, _ = PATCHES[role]
    # Include the whole validation path even when the mutation is in ackable_cursor.
    code = original[original.index('def _validate_state('):original.index('def _atomic_write(')]
    if mode == 'ackable':
        code += original[original.index('def ackable_cursor('):original.index('def commit_verified_ack(')]
    return ('Propose up to four input triples distinguishing original behavior from the mutation below. '
            'Return only a JSON array of triples [recovery,pending,banked], or [] if no witness. '
            'recovery is one of none, valid (kind legacy_pending_ack), wrong_kind (kind unknown), scalar (integer 7). '
            'pending and banked are booleans for presence of an otherwise valid matching cursor and one valid banked row. '
            'All other fields valid; errors compared by exception class, not text. Do not write code.\n'
            + code + '\nOriginal: '+old+'\nMutation: '+new)


def collect(directory, source_sha):
    from reviewer.matrix import ROSTER
    original = fetch_source()
    models = ('qwen', 'smol', 'granite', 'phi3', 'phi4')
    expected = {m+'-'+r for m in models for r in PATCHES}
    seen = set()
    baselines = {}
    for role, (old, new, mode, selector) in PATCHES.items():
        changed = replace_once(original, old, new)
        baselines[role] = {'selector': selector, 'grid': paired(original, changed, mode, enumerate_inputs())}
    results = []
    for path in sorted(Path(directory).glob('mutant-*/result.json')):
        row = json.loads(path.read_text())
        worker = row['worker']
        if (worker not in expected or worker in seen or worker != row['model']+'-'+row['role']
                or row['source_sha'] != source_sha or row['target_head'] != SOURCE or row['target'] != REPO
                or row['weight_sha256'] != ROSTER[row['model']].sha256):
            raise ValueError('receipt identity mismatch')
        seen.add(worker)
        try:
            inputs = candidates(row['output'], row['finish'])
        except ValueError:
            results.append({'worker': worker, 'status': 'INVALID_OR_INCOMPLETE'})
            continue
        role = row['role']
        old, new, mode, _ = PATCHES[role]
        checks = paired(original, replace_once(original, old, new), mode, inputs)
        baseline = baselines[role]['grid'][:len(inputs)]
        results.append({'worker': worker, 'status': 'EXECUTED', 'checks': checks,
                        'matched_budget_baseline': baseline,
                        'witnesses': sum(x['different'] for x in checks),
                        'baseline_witnesses': sum(x['different'] for x in baseline)})
    return {'source_sha': source_sha, 'target_head': SOURCE, 'target_blob': BLOB,
            'target_sha256': SOURCE_SHA256, 'baseline': baselines, 'missing': sorted(expected-seen), 'rows': results}


if __name__ == '__main__':
    import sys
    print(json.dumps(collect(sys.argv[1], sys.argv[2]), indent=2))
