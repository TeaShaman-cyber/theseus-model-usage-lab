"""Reproduce the fifth-round arithmetic crosscheck using only inspected pure definitions."""
import ast, hashlib, json, sys, itertools
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parents[2]/'nemotron-reviewer'))
from round5_gold import build_cases, audit, inputs, oracle, SAFE
PIN='b9f863ca3f137d57a635cdf32c38a2cb08cb4ddb7772a9fad81745d6800292e5'
NAMES={'rounding':{'00':'A5_correct','C1':'A5_m1','C2':'A5_m2','C12':'A5_cross','U1':'A5_bugA','U2':'A5_bugC','U12':'A5_bugAC'},
       'squares':{'00':'S5_v18','A':'S5_v10','B':'S5_v12','AB':'S5_v03'}}
def math_fn(code):
    ns={'__builtins__':SAFE}
    exec(code,ns)
    return ns['measure']
def main():
    raw=(ROOT/'verify_alice_review.py').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==PIN
    tree=ast.parse(raw)
    names={n for vs in NAMES.values() for n in vs.values()}|{'S5_correct'}
    nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]
    assert {n.name for n in nodes}==names and len(nodes)==len(names)
    ns={'__builtins__':SAFE}
    exec(compile(ast.Module(body=nodes,type_ignores=[]),'<pinned Alice math>','exec'),ns)
    prior=ROOT.parents[1]/'20261203-round4-math/alice-contribution/verify_alice_review-revised.py'
    old={n.name:ast.dump(n) for n in ast.parse(prior.read_bytes()).body if isinstance(n,ast.FunctionDef)}
    new={n.name:ast.dump(n) for n in tree.body if isinstance(n,ast.FunctionDef)}
    assert all(new[k]==v for k,v in old.items())
    cases,gold=build_cases()
    a=ROOT.parent
    assert json.loads(json.dumps(cases))==json.loads((a/'cases.json').read_text())
    assert gold==json.loads((a/'gold.json').read_text())
    frozen=json.loads((a/'audit.json').read_text())
    assert json.loads(json.dumps(audit()))==frozen
    pinned={r['id']:r for r in frozen['rows']}
    by_id={c['id']:c for c in cases}
    results=[]
    for c in cases:
        k=c['id'];g=gold[k];family=c['family'];v=g['variant']
        f=math_fn(c['code']); other=ns[NAMES[family][v]]
        ref=ns['S5_correct' if family=='squares' else 'A5_correct']
        count=wrong=rd=idiff=0
        for args in inputs(family):
            expected=oracle(family,args);actual=f(*args)
            rd+=not(type(ref(*args)) is int and ref(*args)==expected)
            idiff+=not(type(other(*args)) is int and other(*args)==actual)
            wrong+=actual!=expected
            count+=1
        assert count==pinned[k]['inputs'] and wrong==pinned[k]['mismatches'] and rd==idiff==0
        results.append({'id':k,'family':family,'variant':v,'inputs':count,'mismatches':wrong,'oracle_disagreements':rd,'implementation_disagreements':idiff})
    first=json.loads((a/'first-adjudication.json').read_text())
    count=0
    for row in first['rows']:
        k=row['response_id'].rsplit('-',1)[0];g=gold[k];family=by_id[k]['family'];v=g['variant']
        for finding in row['findings']:
            args=finding['args']
            assert ns[NAMES[family][v]](*args)==finding['observed']
            assert oracle(family,args)==finding['expected']
            count+=1
            base=next(c for c in cases if c['family']==family and gold[c['id']]['variant']=='00')
            for line,cf in finding['one_line_restorations'].items():
                lines=by_id[k]['code'].splitlines();i=int(line)-1
                lines[i]=base['code'].splitlines()[i]
                restored=math_fn('\n'.join(lines)+'\n')
                assert restored(*args)==cf['output']
                assert (restored(*args)==finding['expected'])==cf['restores_witness']
                assert sum(restored(*t)!=oracle(family,t) for t in inputs(family))==cf['remaining_domain_errors']
    assert count==20
    # Alternative repairs are not the same intervention as restoring a frozen line.
    ab=next(c for c in cases if gold[c['id']]['variant']=='AB')
    b=next(c for c in cases if c['family']=='squares' and gold[c['id']]['variant']=='B')
    aa=next(c for c in cases if c['family']=='squares' and gold[c['id']]['variant']=='A')
    variants={
      'AB_conditional_constant_line3':ab['code'].replace('rest = 1 +','rest = int(n > 0) +'),
      'A_range_from_one_line3':aa['code'].replace('range(2, n+1)','range(1, n+1)'),
      'B_replace_correct_first_with_zero_line2':b['code'].replace('first = int(n > 0)','first = 0'),
    }
    repairs={}
    for name,src in variants.items():
        f=math_fn(src)
        repairs[name]={'source':src,'mismatches':sum(f(*args)!=oracle('squares',args) for args in inputs('squares'))}
    assert [v['mismatches'] for v in repairs.values()]==[0,0,1]
    # Both single restorations on the unequal-effect overlap change but do not fix.
    n=0
    for args in inputs('rounding'):
        a1,b1,d=args
        if a1%d and b1%d:
            e=oracle('rounding',args)
            assert ns['A5_bugAC'](*args)==e+1
            assert ns['A5_bugA'](*args)==e-1
            assert ns['A5_bugC'](*args)==e+2
            n+=1
    assert n==452
    print(json.dumps({'source_sha256':PIN,'rows':results,'case_input_executions':sum(r['inputs'] for r in results),'oracle_disagreements':sum(r['oracle_disagreements'] for r in results),'implementation_disagreements':sum(r['implementation_disagreements'] for r in results),'concrete_witnesses_crosschecked':count,'alternative_repairs':repairs,'unequal_overlap':n,'prior_functions_unchanged':len(old),'scope':'Inspected pure round5 functions only; no full module run, earlier functions compared by AST. Some oracles share arithmetic structure; not independent human peer review.'},sort_keys=True,indent=2))
if __name__=='__main__':main()
