"""Reuse #28 mutation tasks, #30 graph/DuckDB retrieval, native runner and custody."""
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import time

from cpu_quality import QualityHandler, run_prompt
from symbol_evidence import index, segment, select, sql_select

ROOT = Path(__file__).resolve().parent.parent/'runs/20261201-roi-harness-transfer'
_spec = importlib.util.spec_from_file_location('historical_mutants', ROOT/'mutants.py')
prior = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(prior)
PATCHES, SOURCE_SHA256 = prior.PATCHES, prior.SOURCE_SHA256
ORIGINAL = (ROOT/'forum_state.py.txt').read_text()
if hashlib.sha256(ORIGINAL.encode()).hexdigest() != SOURCE_SHA256:
    raise ValueError('historical source pin mismatch')
GRAMMAR, = [ast.literal_eval(node.value) for node in ast.walk(ast.parse((ROOT/'swarm.py.txt').read_text()))
            if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Subscript)
            and ast.unparse(node.targets[0]) == "options['grammar']"]


def evidence(role):
    old, _, _, _ = PATCHES[role]
    path = 'forum_state.py'
    if ORIGINAL.count(old) != 1:
        raise ValueError('ambiguous changed symbol')
    line = ORIGINAL[:ORIGINAL.index(old)].count('\n')+1
    nodes, edges, unknown = index({path: ORIGINAL})
    seed, = [k for k,v in nodes.items() if v['start']<=line<=v['end']]
    selected = sql_select(edges, [seed])
    if set(selected) != select(edges,[seed]):
        raise ValueError('independent graph traversal disagreement')
    segments = [dict(segment(path,ORIGINAL,nodes[k]['start'],nodes[k]['end']),symbol=k.split(':',1)[1])
                for k in sorted(selected,key=lambda k:nodes[k]['start'])]
    return {'revision':prior.SOURCE,'seed':seed,'symbols':selected,'segments':segments,
            'calls':[e for e in edges if e[0] in selected and e[1] in selected],
            'unresolved_count':sum(x[0] in selected for x in unknown),
            'completeness':'UNKNOWN','qa_coverage':'UNKNOWN',
            'limitations':'Static direct-call candidates; global bindings, dynamic calls and QA coverage are not resolved.'}


def prompts(role):
    baseline = prior.prompt(role, ORIGINAL)
    prefix = baseline.split('def _validate_state(',1)[0]
    old,new,_,_=PATCHES[role]
    # Keep the original question, type/domain, mutation and response contract intact.
    packet = evidence(role)
    text = prefix + 'Evidence graph:\n' + json.dumps({k:v for k,v in packet.items() if k!='segments'},sort_keys=True)+'\n'
    text += '\n'.join(f"{s['path']}:{s['start']}-{s['end']}\n{s['text']}" for s in packet['segments'])
    return baseline, text+'\nOriginal: '+old+'\nMutation: '+new


def payload(native):
    body=json.loads(native)
    if body.get('tools') or not isinstance(body.get('messages'),list):
        raise ValueError('mandatory graph packet requires no model tools')
    return json.dumps({'model':'local-review-cpu','messages':body['messages'],'stream':True,
                       'stream_options':{'include_usage':True},'max_tokens':128,'temperature':0,
                       'seed':7,'cache_prompt':False,'grammar':GRAMMAR}).encode()


class Handler(QualityHandler):
    def provider_payload(self, native):
        return payload(native)


def score(role,raw,finish,complete=True):
    try:
        values=prior.candidates(raw,finish) if complete else prior.candidates('', 'length')
    except (ValueError,TypeError):
        return {'valid':False,'detected':False,'inputs':[],'checks':[],'seeded_witnesses':None}
    old,new,mode,_=PATCHES[role]
    mutated=prior.replace_once(ORIGINAL,old,new)
    checks=prior.paired(ORIGINAL,mutated,mode,values)
    baseline=prior.paired(ORIGINAL,mutated,mode,prior.enumerate_inputs()[:len(values)])
    return {'valid':True,'detected':any(x['different'] for x in checks),'inputs':values,'checks':checks,
            'seeded_witnesses':sum(x['different'] for x in baseline)}


def main(binary):
    rows=[]
    for i,role in enumerate(PATCHES):
        start=time.monotonic(); direct,full=prompts(role); graph_seconds=time.monotonic()-start
        for arm,prompt in ((('direct',direct),('native',full)) if i%2==0 else (('native',full),('direct',direct))):
            result=run_prompt(binary,prompt,arm,Handler)
            result.update(role=role,source_sha256=SOURCE_SHA256,graph_seconds=graph_seconds if arm=='native' else 0)
            result['score']=score(role,result.get('raw',''),result['request'].get('finish'),result['transport_complete'])
            rows.append(result)
            Path('roi.json').write_text(json.dumps({'rows':rows},sort_keys=True,indent=2)+'\n')
            print(role,arm,result['transport_complete'],result['score']['detected'],flush=True)
    return len(rows)==8 and all(x['request_count']==1 for x in rows)


if __name__=='__main__':
    raise SystemExit(0 if main(sys.argv[1]) else 1)
