"""New, locally authored, bounded numerical fixtures; no external code."""
from itertools import product, combinations

# The first source is correct; mutation replaces exactly one line.
FAMILIES = {
    'circular_window': (
        'For a list a of 1..5 integers in -2..2 and 1 <= w <= len(a), return the maximum sum of w consecutive entries on the circular list. Each window uses distinct positions.',
        """def measure(a, w):
    n = len(a)
    current = sum(a[:w])
    best = current
    for start in range(1, n):
        current += a[(start + w - 1) % n] - a[start - 1]
        best = max(best, current)
    return best
""", 'range(1, n)', 'range(1, n - 1)'),
    'distance_pairs': (
        'For a list a of 0..5 integers in -2..2 and integer 1 <= d <= 3, return the number of unordered pairs of distinct positions whose values differ by at most d.',
        """def measure(a, d):
    b = sorted(a)
    left = 0
    count = 0
    for right in range(len(b)):
        while b[right] - b[left] > d:
            left += 1
        count += right - left
    return count
""", '> d:', '>= d:'),
    'weighted_midpoint': (
        'For a list weights of 1..5 integers in 1..3, return the smallest zero-based index i for which twice the sum of weights through i is at least the sum of all weights.',
        """def measure(weights):
    total = sum(weights)
    cumulative = 0
    for i, weight in enumerate(weights):
        cumulative += weight
        if 2 * cumulative >= total:
            return i
""", '>= total:', '> total:'),
    'polynomial': (
        'For a list coefficients of 0..5 integers in -2..2 and integer x in -2..2, return the exact integer sum of coefficients[i] * x**i for all i. The empty sum is zero.',
        """def measure(coefficients, x):
    result = 0
    for c in reversed(coefficients):
        result = result * x + c
    return result
""", 'reversed(coefficients)', 'coefficients'),
    'divisible_subsets': (
        'For a list a of 0..5 integers in 0..3, integer 0 <= k <= len(a), and integer 2 <= m <= 4, return the number of k-element subsets of positions whose values sum to a multiple of m. The empty subset counts when k=0.',
        """def measure(a, k, m):
    dp = [[0] * m for _ in range(k + 1)]
    dp[0][0] = 1
    for value in a:
        for size in range(k, 0, -1):
            for residue in range(m):
                dp[size][(residue + value) % m] += dp[size - 1][residue]
    return dp[k][0]
""", 'range(k, 0, -1)', 'range(1, k + 1)'),
    'alternating_run': (
        'For a list a of 0..5 integers in -2..2, return the maximum length of a contiguous slice with alternating parity of consecutive elements. Return zero for the empty list.',
        """def measure(a):
    best = length = 0
    for i, value in enumerate(a):
        if i and value % 2 != a[i - 1] % 2:
            length += 1
        else:
            length = 1
        best = max(best, length)
    return best
""", 'length = 1', 'length = 0'),
}


def lists(values, minimum=0):
    for n in range(minimum, 6):
        for a in product(values, repeat=n):
            yield list(a)


def inputs(family):
    if family == 'circular_window':
        return ((a, w) for a in lists(range(-2,3),1) for w in range(1,len(a)+1))
    if family == 'distance_pairs':
        return ((a,d) for a in lists(range(-2,3)) for d in range(1,4))
    if family == 'weighted_midpoint':
        return ((a,) for a in lists(range(1,4),1))
    if family == 'polynomial':
        return ((a,x) for a in lists(range(-2,3)) for x in range(-2,3))
    if family == 'divisible_subsets':
        return ((a,k,m) for a in lists(range(4)) for k in range(len(a)+1) for m in range(2,5))
    if family == 'alternating_run':
        return ((a,) for a in lists(range(-2,3)))
    raise ValueError(family)


def oracle(family,args):
    if family == 'circular_window':
        a,w=args
        return max(sum((a+a)[i:i+w]) for i in range(len(a)))
    if family == 'distance_pairs':
        a,d=args
        return sum(abs(x-y)<=d for x,y in combinations(a,2))
    if family == 'weighted_midpoint':
        weights,=args
        expanded=[i for i,w in enumerate(weights) for _ in range(w)]
        return expanded[(len(expanded)-1)//2]
    if family == 'polynomial':
        a,x=args
        return sum(c*x**i for i,c in enumerate(a))
    if family == 'divisible_subsets':
        a,k,m=args
        return sum(sum(s)%m==0 for s in combinations(a,k))
    if family == 'alternating_run':
        a,=args
        return max((j-i for i in range(len(a)+1) for j in range(i,len(a)+1)
                    if all((x-y)%2 for x,y in zip(a[i:j],a[i+1:j]))),default=0)
    raise ValueError(family)


def build_cases():
    cases,gold=[],{}
    for i,(family,(contract,correct,old,new)) in enumerate(FAMILIES.items()):
        assert correct.count(old)==1
        wrong=correct.replace(old,new)
        changed=[j for j,(a,b) in enumerate(zip(correct.splitlines(),wrong.splitlines()),1) if a!=b]
        assert len(changed)==1
        pair=[(correct,False),(wrong,True)]
        if i%2:pair.reverse()
        for suffix,(code,positive) in zip('ab',pair):
            case=family+'-'+suffix
            cases.append({'id':case,'family':family,'contract':contract,'code':code})
            gold[case]={'positive':positive,'changed_line':changed[0]}
    return cases,gold


def audit():
    cases,gold=build_cases()
    result=[]
    for row in cases:
        # Execute only exact local authored literals above, never model output.
        ns={'__builtins__':{'len':len,'sum':sum,'max':max,'range':range,'sorted':sorted,
                           'enumerate':enumerate,'reversed':reversed}}
        exec(row['code'],ns)
        count=bad=0
        first=None
        for args in inputs(row['family']):
            expected=oracle(row['family'],args)
            observed=ns['measure'](*args)
            count+=1
            if type(observed) is not int or observed!=expected:
                bad+=1
                if first is None:first={'args':args,'expected':expected,'observed':observed}
        result.append({'case':row['id'],'positive':gold[row['id']]['positive'],
                       'inputs':count,'mismatches':bad,'first_witness':first})
    return result
