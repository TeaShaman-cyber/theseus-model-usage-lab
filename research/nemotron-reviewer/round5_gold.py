"""Finite mathematical diagnostic: equivalent forms and unequal deviations."""
from itertools import product
import hashlib

BASE={
'rounding':"""def measure(a, b, d):
    q1, r1 = divmod(a, d)
    q2, r2 = divmod(b, d)
    first = q1 + int(r1 != 0)
    second = q2 + int(r2 != 0)
    return first + second
""",
'squares':"""def measure(n):
    first = int(n > 0)
    rest = sum(k*k for k in range(2, n+1))
    return first + rest
""",
}
CONTRACT={
'rounding':'Given integers a,b in 0..15 and d in 2..5, return the sum of the least nonnegative integer u with u*d >= a and the least nonnegative integer v with v*d >= b. Each quantity is rounded separately. Only the returned sum is specified.',
'squares':'Given an integer n in 0..1023, return the sum of the squares of all integers from 1 through n inclusive. The empty sum for n=0 is zero.',
}
CHANGES={
'C1':[(4,'    first = q1 + int(r2 != 0)')],
'C2':[(5,'    second = q2 + int(r1 != 0)')],
'U1':[(4,'    first = q1')],
'U2':[(5,'    second = q2 + 3 * int(r2 != 0)')],
'A':[(2,'    first = 0')],
'B':[(3,'    rest = 1 + sum(k*k for k in range(2, n+1))')],
}
VARIANTS={'rounding':('00','C1','C2','C12','U1','U2','U12'),'squares':('00','A','B','AB')}
SINGLE={'00':(),'C1':('C1',),'C2':('C2',),'C12':('C1','C2'),
        'U1':('U1',),'U2':('U2',),'U12':('U1','U2'),'A':('A',),'B':('B',),'AB':('A','B')}
SAFE={'sum':sum,'range':range,'int':int,'divmod':divmod}

def inputs(family):
    if family=='rounding':return product(range(16),range(16),range(2,6))
    if family=='squares':return ((n,) for n in range(1024))
    raise ValueError(family)

def oracle(family,args):
    if family=='rounding':
        a,b,d=args
        return sum(next(k for k in range(n+1) if k*d>=n) for n in (a,b))
    if family=='squares':
        n,=args
        return n*(n+1)*(2*n+1)//6
    raise ValueError(family)

def build_cases():
    rows=[];gold={}
    for family,variants in VARIANTS.items():
        order=sorted(variants,key=lambda v:hashlib.sha256(('round5:'+family+':'+v).encode()).hexdigest())
        for i,v in enumerate(order,1):
            lines=BASE[family].splitlines()
            changes=[change for name in SINGLE[v] for change in CHANGES[name]]
            for line,text in changes:lines[line-1]=text
            k=f'{family}-{i}'
            rows.append({'id':k,'family':family,'contract':CONTRACT[family],'code':'\n'.join(lines)+'\n'})
            gold[k]={'variant':v,'positive':v not in ('00','C12'),'changed_lines':sorted(n for n,_ in changes),
                      'domain':'fixed','family':family}
    rows.sort(key=lambda c:hashlib.sha256(('round5-order:'+c['id']).encode()).hexdigest())
    return rows,gold

def audit():
    cases,gold=build_cases()
    fs={}
    rows=[]
    for c in cases:
        k=c['id'];g=gold[k];family=c['family'];v=g['variant']
        ns={'__builtins__':SAFE}
        # Only exact authored pure mathematical definitions.
        exec(c['code'],ns)
        f=ns['measure']
        fs[family,v]=f
        count=wrong=0;first=None
        for args in inputs(family):
            expected=oracle(family,args);observed=f(*args)
            count+=1
            if type(observed) is not int or expected!=observed:
                wrong+=1
                if first is None:first={'args':args,'expected':expected,'observed':observed}
        rows.append({'id':k,**g,'inputs':count,'mismatches':wrong,'fraction':wrong/count,'first_witness':first})
    # Explicitly check complete compensation, near compensation, and interventions.
    overlap=neither=0;near=[]
    for args in inputs('rounding'):
        expected=oracle('rounding',args)
        cross=[fs['rounding',v](*args) for v in ('C1','C2','C12')]
        assert cross[2]==expected
        assert (cross[0]-expected)==-(cross[1]-expected)
        u1,u2,u12=(fs['rounding',v](*args) for v in ('U1','U2','U12'))
        if u1!=expected and u2!=expected:
            overlap+=1
            assert u12==expected+1 and u1==expected-1 and u2==expected+2
            assert u1!=u12 and u2!=u12
            neither+=int(u1!=expected and u2!=expected)
    for args in inputs('squares'):
        expected=oracle('squares',args)
        if fs['squares','AB'](*args)!=expected:
            near.append(list(args))
            assert fs['squares','A'](*args)==expected
            assert fs['squares','B'](*args)==fs['squares','AB'](*args)
    return {'rows':rows,'total_case_inputs':sum(r['inputs'] for r in rows),
            'unequal_both_active':overlap,'unequal_neither_single_restores':neither,
            'near_failure_inputs':near}
