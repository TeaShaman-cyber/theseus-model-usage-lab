"""Cross-check only the inspected pure mathematical section E of Alice's contribution."""
import ast
import hashlib
import itertools
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[2] / 'nemotron-reviewer'))
from fresh_math_gold import build_cases, inputs, oracle

PIN = '7ee576b03f01bed1950327ce1b1ccadf69b946369f69f1746f5751a46ba71a9f'
NAMES = {
    'circular_window': ('o_circ', 'circ3'),
    'distance_pairs': ('o_pairs', 'pairs3'),
    'weighted_midpoint': ('o_balance', 'bal3'),
    'polynomial': ('o_poly', 'poly3'),
    'divisible_subsets': ('o_subsets', 'sub3'),
    'alternating_run': ('o_alt', 'alt3'),
}
BUILTINS = {k: v for k, v in vars(__import__('builtins')).items()
            if k in ('len','sum','max','range','sorted','enumerate','reversed','all','abs','AssertionError')}
def same(a,b):
    return type(a) is type(b) and a == b

def main():
    raw = (ROOT / 'verify_alice_review.py').read_bytes()
    assert hashlib.sha256(raw).hexdigest() == PIN
    tree = ast.parse(raw)
    names = {name for o,p in NAMES.values() for name in (o,p+'_correct',p+'_buggy')}
    nodes = [n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]
    assert len(nodes) == len(names)
    assert {n.name for n in nodes} == names
    # Fixed inspected mathematical function bodies only, no module main or imports.
    ns = {'__builtins__':BUILTINS,'itertools':itertools}
    exec(compile(ast.Module(body=nodes,type_ignores=[]),'<pinned Alice math functions>','exec'),ns)
    cases,gold = build_cases()
    frozen = ROOT.parent
    assert json.loads(json.dumps(cases)) == json.loads((frozen/'cases.json').read_text())
    assert gold == json.loads((frozen/'gold.json').read_text())
    audit={r['case']:r for r in json.loads((frozen/'exhaustive-audit.json').read_text())}
    result=[]
    for case in cases:
        k=case['id']; family=case['family']; positive=gold[k]['positive']
        local={'__builtins__':BUILTINS}
        exec(case['code'],local)
        o,p=NAMES[family]; fn=ns[p+('_buggy' if positive else '_correct')]
        count=mismatches=oracle_disagreements=implementation_disagreements=0
        for args in inputs(family):
            expected=oracle(family,args); actual=local['measure'](*args)
            other_expected=ns[o](*args); other_actual=fn(*args)
            count+=1
            mismatches+=not same(actual,expected)
            oracle_disagreements+=not same(expected,other_expected)
            implementation_disagreements+=not same(actual,other_actual)
        assert count==audit[k]['inputs']
        assert mismatches==audit[k]['mismatches']
        assert oracle_disagreements==implementation_disagreements==0
        result.append({'case':k,'inputs':count,'mismatches':mismatches,
                       'oracle_disagreements':oracle_disagreements,
                       'implementation_disagreements':implementation_disagreements})
    print(json.dumps({'source_sha256':PIN,'rows':result,
                      'case_input_executions':sum(r['inputs'] for r in result),
                      'oracle_disagreements':sum(r['oracle_disagreements'] for r in result),
                      'implementation_disagreements':sum(r['implementation_disagreements'] for r in result),
                      'scope':'Only section E selected pure functions. Earlier rounds not rerun. No model response code executed.'},sort_keys=True,indent=2))
if __name__=='__main__':main()
