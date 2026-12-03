"""Finite, locally authored mathematical examples, fixed before inference."""
from itertools import product
import hashlib

BASE = {
    'derivative': """def measure(c, x):
    if x == 0:
        return c[1]
    result = 0
    for i in range(len(c) - 1, 0, -1):
        result = result * x + i * c[i]
    return result
""",
    'ceil_division': """def measure(n, d):
    return (n + d - 1) // d
""",
    'slice_count': """def measure(a, l, r):
    start = l
    stop = r + 1
    return sum(a[start:stop])
""",
    'rounded_blocks': """def measure(a, b, d):
    q1, r1 = divmod(a, d)
    q2, r2 = divmod(b, d)
    first = q1 + int(r1 != 0)
    second = q2 + int(r2 != 0)
    return first + second
""",
}
CHANGES = {
    'derivative': [('return c[1]', 'return c[0]')],
    'ceil_division': [('(n + d - 1)', '(n + d)')],
    'slice_count': [('start = l', 'start = l + 1'), ('stop = r + 1', 'stop = r + 2')],
    'rounded_blocks': [('first = q1 + int(r1 != 0)', 'first = q1'),
                       ('second = q2 + int(r2 != 0)', 'second = q2 + 2 * int(r2 != 0)')],
}
CONTRACT = {
    'derivative': 'Given a list c of 2..4 integers in -2..2 and integer x in {domain}, return the derivative at x of the polynomial sum(c[i]*x**i). Return the exact integer.',
    'ceil_division': 'Given integers n in 0..63 and d in {domain}, return the least nonnegative integer k such that k*d >= n.',
    'slice_count': 'Given a list a of 1..6 integers each 0 or 1 and indices 0 <= l <= r < len(a), return the number of ones at positions l through r inclusive.',
    'rounded_blocks': 'Given integers a,b in 0..15 and d in 2..5, return the sum of the least nonnegative integer u with u*d >= a and the least nonnegative integer v with v*d >= b. Each quantity is rounded separately.',
}
DOMAINS={'derivative': {'dense':'0..1','sparse':'-32..32'},
         'ceil_division': {'dense':'2..4','sparse':'30..32'}}
SAFE={'len':len,'sum':sum,'range':range,'divmod':divmod,'int':int}


def inputs(family,domain):
    if family=='derivative':
        xs=range(2) if domain=='dense' else range(-32,33)
        return ((list(c),x) for n in range(2,5) for c in product(range(-2,3),repeat=n) for x in xs)
    if family=='ceil_division':
        ds=range(2,5) if domain=='dense' else range(30,33)
        return product(range(64),ds)
    if family=='slice_count':
        return ((list(a),l,r) for n in range(1,7) for a in product(range(2),repeat=n) for l in range(n) for r in range(l,n))
    if family=='rounded_blocks':
        return product(range(16),range(16),range(2,6))
    raise ValueError(family)


def oracle(family,args):
    if family=='derivative':
        c,x=args
        return sum(i*c[i]*x**(i-1) for i in range(1,len(c)))
    if family=='ceil_division':
        n,d=args
        return next(k for k in range(n+1) if k*d>=n)
    if family=='slice_count':
        a,l,r=args
        return sum(1 for i,v in enumerate(a) if l<=i<=r and v==1)
    if family=='rounded_blocks':
        a,b,d=args
        return sum(next(k for k in range(n+1) if k*d>=n) for n in (a,b))
    raise ValueError(family)


def build_cases():
    rows=[];gold={}
    for family,base in BASE.items():
        domains=DOMAINS.get(family,{'fixed':None})
        block='rarity' if family in DOMAINS else 'interaction'
        specs=[]
        for domain,value in domains.items():
            for variant in (('00','A') if block=='rarity' else ('00','A','B','AB')):
                code=base
                for flag,(old,new) in zip('AB',CHANGES[family]):
                    if flag in variant:
                        assert code.count(old)==1
                        code=code.replace(old,new)
                changed=[i for i,(l,r) in enumerate(zip(base.splitlines(),code.splitlines()),1) if l!=r]
                assert len(changed)==(0 if variant=='00' else len(variant))
                specs.append((domain,value,variant,code,changed))
        # Fixed pseudorandom order, independent of responses.
        specs.sort(key=lambda s:hashlib.sha256(('round4:'+family+':'+s[0]+':'+s[2]).encode()).hexdigest())
        for i,(domain,value,variant,code,changed) in enumerate(specs):
            k=f'{family}-{i+1}'
            rows.append({'id':k,'family':family,'contract':CONTRACT[family].format(domain=value),'code':code})
            gold[k]={'block':block,'domain':domain,'variant':variant,'positive':variant!='00','changed_lines':changed}
    rows.sort(key=lambda c:hashlib.sha256(('round4-order:'+c['id']).encode()).hexdigest())
    return rows,gold


def audit():
    cases,gold=build_cases()
    rows=[];wrong={}
    for row in cases:
        k=row['id'];g=gold[k];family=row['family']
        ns={'__builtins__':SAFE}
        # Only exact authored numerical literals; never model outputs.
        exec(row['code'],ns)
        count=0;bad=set();first=None
        for i,args in enumerate(inputs(family,g['domain'])):
            expected=oracle(family,args);observed=ns['measure'](*args)
            count+=1
            if type(observed) is not int or observed!=expected:
                bad.add(i)
                if first is None:first={'args':args,'expected':expected,'observed':observed}
        wrong[(family,g['domain'],g['variant'])]=bad
        rows.append({'id':k,'family':family,**g,'inputs':count,'mismatches':len(bad),'fraction':len(bad)/count,'first_witness':first})
    rarity=[];interaction=[]
    for family in BASE:
        if family in DOMAINS:
            parts={r['domain']:r for r in rows if r['family']==family and r['variant']=='A'}
            rarity.append({'family':family,'dense_fraction':parts['dense']['fraction'],'sparse_fraction':parts['sparse']['fraction'],
                           'dense_wrong':parts['dense']['mismatches'],'dense_inputs':parts['dense']['inputs'],
                           'sparse_wrong':parts['sparse']['mismatches'],'sparse_inputs':parts['sparse']['inputs']})
        else:
            a,b,ab=(wrong[(family,'fixed',v)] for v in ('A','B','AB'))
            n=next(r['inputs'] for r in rows if r['family']==family)
            intersection=a&b
            assert ab==a^b
            interaction.append({'family':family,'inputs':n,'a_wrong':len(a),'b_wrong':len(b),'ab_wrong':len(ab),
                                'a_only_wrong':len(a-b),'b_only_wrong':len(b-a),'compensated':len(intersection-ab),
                                'both_correct':n-len(a|b)})
    return {'rows':rows,'rarity':rarity,'interaction':interaction,'total_case_inputs':sum(r['inputs'] for r in rows)}
