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


def format_prompt(question):
    return ('<|begin_of_text|><|start_header_id|>user<|end_header_id|>\n\n' + question
            + '<|eot_id|><|start_header_id|>assistant<|end_header_id|>\n\n')


def completion_body(role, tokens):
    if (tokens[:2] != [128000, 128006] or tokens.count(128006) != 2
            or tokens.count(128007) != 2 or tokens.count(128009) != 1):
        raise ValueError('Unexpected Llama 3 special-token framing')
    kinds = {'dispatch': 'string', 'rotation': 'number', 'wake': ['number', 'null'], 'budget': 'number'}
    items = {'type': kinds[role]}
    if role == 'dispatch':
        items['maxLength'] = 128
    return {'prompt': tokens, 'temperature': 0, 'seed': 7, 'n_predict': 128,
            'cache_prompt': False, 'json_schema': {'type': 'array', 'minItems': 1,
                                                  'maxItems': 6, 'items': items}}


def finish_reason(response):
    return {'eos': 'stop', 'limit': 'length'}.get(response.get('stop_type'), 'unknown')


def run(key, server, destination):
    if os.environ.get('CODESPACES') != 'true':
        raise RuntimeError('MobileLLM weight execution is restricted to Codespaces')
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
                prompt = format_prompt(build_prompt(task))
                tokens = request('/tokenize', {'content': prompt, 'add_special': False,
                                               'parse_special': True})['tokens']
                body = completion_body(role, tokens)
                response = request('/completion', body, timeout=90)
                row = {'worker': key+'-'+role, 'model': key, 'role': role,
                       'source_sha': source_sha(), 'weight_sha256': model.sha256,
                       'target': tasks['target'], 'target_head': tasks['head'],
                       'finish': finish_reason(response), 'output': response['content'],
                       'seconds': time.monotonic()-start, 'raw': response,
                       'request': body, 'text_prompt': prompt}
                (destination / (role+'.json')).write_text(json.dumps(row, indent=2))
                print(role, row['finish'], response.get('tokens_predicted'), flush=True)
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
