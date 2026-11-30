"""Directed stateful baseline using archived native mutant diffs, not model code."""
import ast
import json
import os
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reviewer-swarm"))
from mutants import fetch_source, module, replace_once  # noqa: E402

ROOT = Path(__file__).resolve().parents[1] / 'runs/20261130-survivor-native'


def apply_native_diff(source, patch):
    header = re.fullmatch(r'# forum_state\.x_(\w+)__mutmut_\d+: survived', patch.splitlines()[0])
    if not header:
        raise ValueError('expected a native survivor diff')
    functions = [node for node in ast.parse(source).body if isinstance(node, ast.FunctionDef)
                 and node.name == header[1]]
    if len(functions) != 1:
        raise ValueError('unknown target function')
    node = functions[0]
    old = [line[1:] for line in patch.splitlines() if line.startswith('-') and not line.startswith('---')]
    new = [line[1:] for line in patch.splitlines() if line.startswith('+') and not line.startswith('+++')]
    if len(old) != 1 or len(new) != 1:
        raise ValueError('expected one changed line')
    lines = source.splitlines(keepends=True)
    body = ''.join(lines[node.lineno-1:node.end_lineno])
    return ''.join(lines[:node.lineno-1]) + replace_once(body, old[0], new[0]) + ''.join(lines[node.end_lineno:])


def cursor(n):
    return {'version': 1, 'timestamp': n, 'comments': n, 'mentions': n, 'seal': str(n)}


def bank(mod, path, n, now):
    return mod.bank_inbox_page(path, {'ack_cursor': cursor(n), 'since_last_visit': {}}, now_ms=now)


def scenario(mod, path, name):
    mod._now_ms = lambda: 9000
    if name in ('legacy-bank', 'legacy-ack'):
        path.write_text(json.dumps({'pending_ack': cursor(1)}))
        os.utime(path, (1, 1))
    if name == 'default-clock':
        return bank(mod, path, 10, None)
    if name == 'legacy-bank':
        return bank(mod, path, 10, 2000)
    if name == 'legacy-ack':
        return mod.commit_verified_ack(path, cursor(1), now_ms=2000)
    if name == 'partial-ack':
        bank(mod, path, 10, 1000)
        bank(mod, path, 20, 2000)
        return mod.commit_verified_ack(path, cursor(10), now_ms=3000)
    if name == 'empty-ackable':
        return mod.ackable_cursor(path)
    raise ValueError('unknown scenario')


def observe(source, name):
    mod = module(source)
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / 'state.json'
        try:
            outcome = {'return': scenario(mod, path, name)}
        except (ValueError, TypeError, AttributeError) as exc:
            outcome = {'exception': type(exc).__name__}
        outcome['persisted'] = json.loads(path.read_text()) if path.exists() else None
        return outcome


def run():
    source = fetch_source()
    names = ('default-clock', 'legacy-bank', 'legacy-ack', 'partial-ack', 'empty-ackable')
    originals = {name: observe(source, name) for name in names}
    rows = []
    for patch in sorted(ROOT.glob('*.diff')):
        if not patch.name.startswith(('x_commit_', 'x_bank_', 'x_ackable_')):
            continue
        changed = apply_native_diff(source, patch.read_text())
        hits = [name for name in names if observe(changed, name) != originals[name]]
        rows.append({'selector': patch.stem, 'witnesses': hits})
    return {'source': '2a8cd41a194c00841e367919ce8449f9e0814119', 'scenarios': names, 'rows': rows}


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
