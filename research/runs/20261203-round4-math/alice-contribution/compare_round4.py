"""Cross-check the inspected pure mathematical definitions in Alice section F.

Run from repository checkout with Python 3.12. Does not run the contributed
script's main, earlier rounds, or model-generated text.
"""
import ast
import collections
import hashlib
import itertools
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[2] / 'nemotron-reviewer'))
from round4_gold import build_cases, inputs, oracle, SAFE, audit

PIN = '361062ce019f975173d351e3d87f88564fe7c5ed2b1b5d4f0ba5eac8dc8fdf41'
NAMES = {
    'rounded_blocks': {'00':'A4_correct','A':'A4_v1','B':'A4_v2','AB':'A4_v12'},
    'ceil_division': {'00':'B4_correct','A':'B4_buggy'},
    'derivative': {'00':'C4_fixed','A':'C4_buggy'},
    'slice_count': {'00':'D4_correct','A':'D4_b1','B':'D4_b2','AB':'D4_b12'},
}

def compile_math(code):
    ns = {'__builtins__': SAFE}
    exec(code, ns)
    return ns['measure']

def same(a,b):
    return type(a) is type(b) and a == b

def main():
    raw=(ROOT/'verify_alice_review.py').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==PIN
    tree=ast.parse(raw)
    names={n for v in NAMES.values() for n in v.values()}|{'ceil_direct','C4_run','C4_oracle'}
    nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]
    assert len(nodes)==len(names) and {n.name for n in nodes}==names
    # Explicit, inspected, hash-pinned pure arithmetic functions only.
    ns={'__builtins__':SAFE}
    exec(compile(ast.Module(body=nodes,type_ignores=[]),'<pinned Alice mathematics>','exec'),ns)
    previous=ROOT.parents[1]/'20261203-fresh-math-review/alice-contribution/verify_alice_review-revised.py'
    prev=ast.parse(previous.read_bytes())
    original={n.name:ast.dump(n) for n in prev.body if isinstance(n,ast.FunctionDef)}
    current={n.name:ast.dump(n) for n in tree.body if isinstance(n,ast.FunctionDef)}
    assert all(current[k]==v for k,v in original.items())
    cases,gold=build_cases()
    a=ROOT.parent
    assert json.loads(json.dumps(cases))==json.loads((a/'cases.json').read_text())
    assert gold==json.loads((a/'gold.json').read_text())
    frozen=json.loads((a/'audit.json').read_text())
    assert json.loads(json.dumps(audit()))==frozen
    pinned={r['id']:r for r in frozen['rows']}
    results=[]
    sets={}
    for c in cases:
        k=c['id'];g=gold[k];family=c['family'];variant=g['variant'];domain=g['domain']
        fn=compile_math(c['code'])
        other=ns[NAMES[family][variant]]
        ref=ns['C4_oracle'] if family=='derivative' else ns[NAMES[family]['00']]
        count=refdiff=impldiff=0;bad=set()
        for i,args in enumerate(inputs(family,domain)):
            expected=oracle(family,args);actual=fn(*args)
            refdiff+=not same(ref(*args),expected)
            impldiff+=not same(other(*args),actual)
            if not same(actual,expected):bad.add(i)
            count+=1
        assert count==pinned[k]['inputs'] and len(bad)==pinned[k]['mismatches']
        assert refdiff==impldiff==0
        results.append({'id':k,'family':family,'domain':domain,'variant':variant,
                        'inputs':count,'mismatches':len(bad),'reference_disagreements':refdiff,
                        'implementation_disagreements':impldiff})
        sets[(family,domain,variant)]=bad
    # Two distinct interactions; verify full pointwise sets, not just counts.
    interactions=[]
    for family in ('rounded_blocks','slice_count'):
        sa,sb,sab=(sets[(family,'fixed',v)] for v in ('A','B','AB'))
        assert sab==sa^sb
        interactions.append({'family':family,'repair_A_remaining_errors':len(sb),
                             'repair_B_remaining_errors':len(sa),'compensated':len(sa&sb),
                             'combined_errors':len(sab)})
    # Verify all 26 numerical witnesses from first adjudication and their
    # attributed single-line counterfactuals against Alice's implementations.
    first=json.loads((a/'first-adjudication.json').read_text())
    by_id={c['id']:c for c in cases}
    count=0; symbolic=0; partial=0
    for row in first['rows']:
        case_id=row['response_id'].rsplit('-',1)[0]
        g=gold[case_id]; family=by_id[case_id]['family']; names=NAMES[family]
        for finding in row['findings']:
            if finding['kind']=='qualitative':
                symbolic+=1
                assert family=='derivative'
                for c,x in inputs(family,g['domain']):
                    if x==0:
                        assert ns['C4_buggy'](c,x)==c[0] and ns['C4_oracle'](c,x)==c[1]
                continue
            args=finding['args']
            assert ns[names[g['variant']]](*args)==finding['observed']
            assert oracle(family,args)==finding['expected']
            for line,value in finding['one_line_repair_outputs'].items():
                remaining='00'
                if g['variant']=='AB':
                    remaining='B' if int(line)==g['changed_lines'][0] else 'A'
                assert ns[names[remaining]](*args)==value
            partial+=finding['assessment']=='PARTIAL_ATTRIBUTION'
            count+=1
    assert (count,symbolic,partial)==(26,2,2)
    assert sum(r['inputs'] for r in results)==116898
    # Algebraic correction to Alice's prose.
    for n,d in itertools.product(range(64),range(2,33)):
        assert ns['B4_buggy'](n,d)==ns['B4_correct'](n,d)+int(n%d==0)
    print(json.dumps({'source_sha256':PIN,'rows':results,'interactions':interactions,
        'case_input_executions':sum(r['inputs'] for r in results),
        'reference_disagreements':sum(r['reference_disagreements'] for r in results),
        'implementation_disagreements':sum(r['implementation_disagreements'] for r in results),
        'concrete_witnesses_crosschecked':count,'symbolic_claims_crosschecked':symbolic,
        'partial_attributions':partial,
        'previous_round_function_asts_unchanged':len(original),
        'scope':'Selected pure definitions only; earlier round functions unchanged, not rerun. Reference independence limited where algebraic methods coincide; Alice A4_correct and B4_correct are references, not independent transcriptions of original fixed implementation.'},sort_keys=True,indent=2))
if __name__=='__main__':main()
