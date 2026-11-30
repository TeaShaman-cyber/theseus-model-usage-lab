"""Noncommercial local-only MobileLLM experiment; reuse verified cache and prompts."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from reviewer.matrix import Model, cached_weights, request, wait_ready
from reviewer.pilot import source_sha

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / 'reviewer-swarm'))
from swarm import build_prompt  # noqa: E402


def run(key, server, destination):
    pin = json.loads((ROOT / 'models.json').read_text())[key]
    model = Model(**{name: pin[name] for name in Model.__dataclass_fields__})
    cache = Path.home() / '.cache/theseus-reviewer/mobilellm-nc'
    cache.mkdir(mode=0o700, parents=True, exist_ok=True)
    weights = cached_weights(model, cache)
    tasks = json.loads((ROOT.parent / 'reviewer-swarm/jit-tasks.json').read_text())
    destination.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (destination / 'server.log').open('w') as log:
        proc = subprocess.Popen([str(server), '-m', str(weights), '--host', '127.0.0.1',
                                 '--port', '18080', '-ngl', '0', '-t', '2', '-c', '4096', '-np', '1'],
                                cwd=server.parent, stdout=log, stderr=subprocess.STDOUT)
        try:
            wait_ready(proc)
            for role, task in tasks['tasks'].items():
                start = time.monotonic()
                response = request('/v1/chat/completions', {
                    'messages': [{'role': 'user', 'content': build_prompt(task)}],
                    'temperature': 0, 'seed': 7, 'max_tokens': 128, 'stream': False,
                    'cache_prompt': False,
                }, timeout=90)
                choice = response['choices'][0]
                row = {'worker': key+'-'+role, 'model': key, 'role': role,
                       'source_sha': source_sha(), 'weight_sha256': model.sha256,
                       'target': tasks['target'], 'target_head': tasks['head'],
                       'finish': choice['finish_reason'], 'output': choice['message'].get('content') or '',
                       'seconds': time.monotonic()-start, 'raw': response}
                (destination / (role+'.json')).write_text(json.dumps(row, indent=2))
                print(role, row['finish'], response.get('usage'), flush=True)
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


if __name__ == '__main__':
    os.umask(0o077)
    run(sys.argv[1], Path(sys.argv[2]).resolve(), Path(sys.argv[3]))
