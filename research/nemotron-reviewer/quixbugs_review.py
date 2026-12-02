"""Fixed educational numerical review pairs, without executing upstream code."""
import ast
import hashlib
import json
import os
from pathlib import Path
import sys

from anchor_evidence import numbered_prompt
from cpu_quality import RUBRIC, assess
from cpu_schema_calibration import ADDENDUM
from family_calibration import exchange, PROFILES
from nim_schema_calibration import run_frozen, readback_frozen
from numerical_readback import verify_row
from numerical_run import stop_reason

ROOT = Path(__file__).resolve().parents[1] / 'runs/20261202-quixbugs-review'
REVISION = '4257f44b0ff1181dedaedee6a447e133219fcebf'
MANIFEST_SHA = '98ed222082c888a3e6339a4e4abc8e117269fd8cbbaf3534120bf54967cd1918'
MODELS = ('super', 'lightning')
CONTRACTS = {
    'bitcount': 'For an integer n from 0 to 1000 return the number of set bits in its binary representation.',
    'bucketsort': 'Return the sorted elements of arr, a list of at most 20 integers, each from 0 to k-1, with 1 <= k <= 20. Empty lists and duplicates are allowed.',
    'find_first_in_sorted': 'Given a sorted list arr of at most 20 integers and an integer x, return the lowest index containing x, or -1 if absent. Empty lists and duplicates are allowed.',
    'gcd': 'For nonnegative integers a and b at most 1000, not both zero, return their greatest common divisor.',
    'get_factors': 'For an integer n from 1 to 10000 return its prime factors in ascending order, with multiplicity; return an empty list for 1.',
    'kth': 'Return sorted(arr)[k] for a nonempty list of at most 20 integers and 0 <= k < len(arr). Duplicates are allowed.',
    'lis': 'For a list of at most 20 distinct integers, return the length of its longest strictly increasing subsequence, or 0 for an empty list.',
    'max_sublist_sum': 'Return the maximum sum of a contiguous slice of a list of at most 20 integers. The empty slice is allowed and has sum 0.',
    'mergesort': 'Return the sorted elements of a list of at most 20 integers, including empty lists and duplicates.',
    'pascal': 'For integer 1 <= n <= 10 return the first n rows of Pascal’s triangle, starting with [1].',
    'possible_change': 'Return the number of unordered combinations of coins with unlimited reuse summing to total. Coins are distinct positive integer denominations at most 20; at most 6 denominations. Total is an integer from -20 to 20; a negative total has zero combinations.',
    'to_base': 'Represent a positive integer num <= 10000 in integer base b, 2 <= b <= 36, using 0-9 and uppercase A-Z, most significant digit first.',
}
# Human-derived concrete examples, kept apart from model-facing source and contract.
WITNESSES = {
    'bitcount': ([1], '1', 'does not terminate: n stays 1'),
    'bucketsort': ([[2,0],3], '[0, 2]', '[0, 0]'),
    'find_first_in_sorted': ([[1],2], '-1', 'IndexError at arr[1]'),
    'gcd': ([13,13], '13', 'recurses repeatedly with (0, 13)'),
    'get_factors': ([101], '[101]', '[]'),
    'kth': ([[1,2],1], '2', 'recurses to kth([], 1), then IndexError'),
    'lis': ([[1,2,0]], '2', '1'),
    'max_sublist_sum': ([[-1,2]], '2', '1'),
    'mergesort': ([[1]], '[1]', 'recurses on the unchanged singleton'),
    'pascal': ([2], '[[1], [1, 1]]', '[[1], [1]]'),
    'possible_change': ([[1],1], '1', 'ValueError unpacking empty coins in recursive branch'),
    'to_base': ([31,16], '1F', 'F1'),
}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def extract(raw, family):
    text = raw.decode('utf-8')
    nodes = ast.parse(text).body
    funcs = [n for n in nodes if isinstance(n, ast.FunctionDef)]
    if len(funcs) != 1 or funcs[0].name != family:
        raise ValueError('unexpected upstream function')
    selected = [n for n in nodes if isinstance(n, (ast.Import, ast.ImportFrom, ast.FunctionDef))]
    if any(not isinstance(n, (ast.Import, ast.ImportFrom, ast.FunctionDef))
           and not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)
                    and isinstance(n.value.value, str)) for n in nodes):
        raise ValueError('unexpected top-level statement')
    lines = text.splitlines(keepends=True)
    return ''.join(lines[min(n.lineno for n in selected)-1:max(n.end_lineno for n in selected)])


def freeze(stage):
    cases, gold, provenance = [], {}, {}
    for i, family in enumerate(CONTRACTS):
        original = (stage/'python_programs'/f'{family}.py').read_bytes()
        corrected = (stage/'correct_python_programs'/f'{family}.py').read_bytes()
        a,b = extract(original,family),extract(corrected,family)
        x,y = a.splitlines(),b.splitlines()
        diff = [j for j,(l,r) in enumerate(zip(x,y),1) if l != r]
        if len(x)!=len(y) or len(diff)!=1:
            raise ValueError('not an aligned one-line repair: '+family)
        tests=(stage/'json_testcases'/f'{family}.json').read_bytes()
        provenance[family]={'original_sha256':digest(original),'corrected_sha256':digest(corrected),
                            'upstream_tests_sha256':digest(tests)}
        pair=[(a,True),(b,False)]
        if i%2:
            pair.reverse()
        for suffix,(code,positive) in zip(('a','b'),pair):
            case=family+'-'+suffix
            cases.append({'id':case,'family':family,'contract':CONTRACTS[family],'code':code})
            args,expected,observed=WITNESSES[family]
            gold[case]={'positive':positive,'changed_line':diff[0],
                        'witness':{'args':args,'expected':expected,
                                   'observed':observed if positive else expected}}
    for name,value in [('cases.json',cases),('gold.json',gold),('provenance.json',provenance)]:
        with (ROOT/name).open('x') as out:
            json.dump(value,out,sort_keys=True,indent=2)
            out.write('\n')
    (ROOT/'LICENSE-QUIXBUGS').write_bytes((stage/'LICENSE').read_bytes())


def fixtures():
    manifest=json.loads((ROOT/'manifest.json').read_bytes())
    for name,sha in manifest['files'].items():
        if digest((ROOT/name).read_bytes())!=sha:
            raise ValueError('fixture hash mismatch: '+name)
    rows=json.loads((ROOT/'cases.json').read_bytes())
    gold=json.loads((ROOT/'gold.json').read_bytes())
    if len(rows)!=24 or len(gold)!=24 or {r['id'] for r in rows}!=set(gold):
        raise ValueError('case identity mismatch')
    return rows,gold


def fixture(case):
    row=next((r for r in fixtures()[0] if r['id']==case),None)
    if row is None:
        raise ValueError('unknown frozen case')
    return row


def source(case):
    return fixture(case)['code']


def prompt(case):
    return render_row(fixture(case))


def render_row(row):
    code=row['code']
    path=row['family']+'.py'
    context={'target':path,'completeness':'UNKNOWN','qa_coverage':'UNKNOWN',
             'segments':[{'path':path,'start':1,'end':len(code.splitlines()),
                          'source_sha256':digest(code.encode()),'text':code}]}
    protocol=('Contract: '+row['contract']+' Only valid inputs are in scope.\n'
              + RUBRIC.replace('one newly added Python verifier','one Python numerical function')
              .replace('what the verifier promises','what the function promises')
              .replace('No tools.\n','No tools.\n'+ADDENDUM+'\n',1))
    rendered=numbered_prompt(context,protocol)
    prefix,encoded=rendered.rstrip('\n').rsplit('\n',1)
    view=json.loads(encoded); segment=view['segments'][0]
    meta=''.join(f'{k}: {view[k]}\n' for k in ('target','completeness','qa_coverage'))
    meta+='segments:\n'+''.join(f'{k}: {segment[k]}\n' for k in ('path','source_sha256','start','end'))
    return prefix+'\n'+meta+'numbered_text:\n'+segment['numbered_text']


def wire(model,case):
    if model not in MODELS:
        raise ValueError('unknown frozen model')
    return json.dumps({**PROFILES[model],'messages':[{'role':'user','content':prompt(case)}],
                       'stream':True,'stream_options':{'include_usage':True},
                       'temperature':1,'top_p':.95,'response_format':{'type':'json_object'}}).encode()


def build_plan():
    return [{'id':f"{row['id']}-{model}",'case':row['id'],'model':model,
             'prompt_sha256':digest(prompt(row['id']).encode()),
             'source_sha256':digest(row['code'].encode()),
             'wire_sha256':digest(wire(model,row['id']))}
            for row in fixtures()[0] for model in MODELS]


def plan():
    raw=(ROOT/'manifest.json').read_bytes()
    if digest(raw)!=MANIFEST_SHA:
        raise ValueError('frozen manifest changed')
    rows=json.loads(raw)['requests']
    if rows!=build_plan():
        raise ValueError('frozen request mismatch')
    return rows


def evaluate(pin,raw):
    return assess(raw,source(pin['case']),True)


def attempt(root,pin):
    try:
        row=exchange(root/pin['id'],pin['model'],'quix-review:'+pin['case'],
                     representation='numbered-text')
    except Exception as exc:
        row={'http':None,'completed':False,'execution_error':type(exc).__name__}
    return {'plan':pin,'result':row}


def stop(row):
    return stop_reason(row) or ('transport_error' if row.get('transport_error') else None)


def run(root):
    return run_frozen(root,plan(),attempt,MANIFEST_SHA,stop=stop)


def verify(root,item):
    result=verify_row(root,item,evaluate=evaluate)
    if result['completed']:
        final=json.loads((root/item['plan']['id']/'provider-final.json').read_bytes())
        raw=final['final_content']
        if digest(raw.encode())!=result['final_sha256']:
            raise ValueError('final answer hash mismatch')
        result['answer']=raw
    return result


def readback(root):
    return readback_frozen(root,plan(),MANIFEST_SHA,verify)


if __name__=='__main__':
    if len(sys.argv)!=3 or sys.argv[1] not in ('--live','--readback'):
        raise SystemExit('explicit --live or --readback and run directory required')
    os.umask(0o077)
    root=Path(sys.argv[2])
    if sys.argv[1]=='--live':
        run(root)
    else:
        print(json.dumps(readback(root),sort_keys=True,indent=2))
