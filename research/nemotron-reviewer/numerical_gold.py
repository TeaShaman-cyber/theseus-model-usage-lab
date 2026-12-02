"""Evaluator-only witnesses for the fixed, trusted synthetic sources."""
from fractions import Fraction

from numerical_pairs import CASES, packet

GOLD = {
    'coverage-a': {'positive': True, 'family': 'double_count'},
    'coverage-b': {'positive': False, 'family': 'double_count'},
    'median-a': {'positive': False, 'family': 'even_midpoint'},
    'median-b': {'positive': True, 'family': 'even_midpoint'},
    'allocation-a': {'positive': True, 'family': 'lost_remainder'},
    'allocation-b': {'positive': False, 'family': 'lost_remainder'},
}

INPUTS = {
    'coverage': [([],), ([(0, 0)],), ([(0, 1), (3, 5)],),
                 ([(2, 4), (0, 2)],), ([(0, 30), (0, 30)],)],
    'median': [([],), ([3],), ([9, -1, 0],), ([1, 7],), ([4, 4, -2, 0],)],
    'allocation': [(0, 3), (9, 3), (1, 1), (2, 5), (1000, 31)],
}


def expected_coverage(intervals):
    return sum(any(start <= day <= end for start, end in intervals) for day in range(31))


def expected_median(values):
    if not values:
        return None
    # Rank by repeated removal of a minimum, independent of target indexing.
    remaining = list(values)
    while len(remaining) > 2:
        remaining.remove(min(remaining))
        remaining.remove(max(remaining))
    return Fraction(sum(remaining), len(remaining))


def expected_allocation(total, slots):
    result = [0] * slots
    for i in range(total):
        result[i % slots] += 1
    return result


ORACLES = {'coverage': ('covered_days', expected_coverage),
           'median': ('median', expected_median),
           'allocation': ('allocate', expected_allocation)}


def witnesses():
    rows = []
    for case in CASES:
        family = case.rsplit('-', 1)[0]
        function, oracle = ORACLES[family]
        namespace = {}
        # Only the six embedded, synthetic, locally authored programs.
        exec(packet(case)['segments'][0]['text'], namespace)
        for args in INPUTS[family]:
            expected = oracle(*args)
            observed = namespace[function](*args)
            rows.append({'case': case, 'args': args, 'expected': expected,
                         'observed': observed, 'correct': observed == expected})
    return rows
