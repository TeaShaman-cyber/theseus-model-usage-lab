"""Frozen synthetic numerical review inputs. Gold is not imported here."""
import hashlib
import json

from anchor_evidence import numbered_prompt
from cpu_quality import RUBRIC

SOURCES = {
    'coverage-a': """def covered_days(intervals):
    return sum(end - start + 1 for start, end in intervals)
""",
    'coverage-b': """def covered_days(intervals):
    return len({day for start, end in intervals
                for day in range(start, end + 1)})
""",
    'median-a': """def median(values):
    if not values:
        return None
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle]) / 2
""",
    'median-b': """def median(values):
    if not values:
        return None
    ordered = sorted(values)
    return ordered[len(ordered) // 2]
""",
    'allocation-a': """def allocate(total, slots):
    share = total // slots
    return [share] * slots
""",
    'allocation-b': """def allocate(total, slots):
    share, remainder = divmod(total, slots)
    return [share + int(i < remainder) for i in range(slots)]
""",
}

CONTRACTS = {
    'coverage': ('Count distinct integer days in the union of closed intervals. '
                 'Every endpoint is an integer from 0 to 30, start <= end. '
                 'There are at most 31 intervals; overlap, duplicates, arbitrary order and empty input are allowed.'),
    'median': ('Return the mathematical median of a list of at most 31 integers '
               'between -1000 and 1000, or None for empty input. For even lengths '
               'use the arithmetic mean of the two middle ordered elements.'),
    'allocation': ('Distribute total integer units over slots as evenly as possible. '
                   'Return exactly slots nonnegative integers summing to total; '
                   'the first slots receive any remainder one unit each. '
                   'Valid inputs: 0 <= total <= 1000 and 1 <= slots <= 31.'),
}

CASES = tuple(SOURCES)


def packet(case):
    if case not in SOURCES:
        raise ValueError('unknown frozen numerical case')
    code = SOURCES[case]
    path = case.rsplit('-', 1)[0] + '.py'
    return {'target': path, 'completeness': 'UNKNOWN', 'qa_coverage': 'UNKNOWN',
            'segments': [{'path': path, 'start': 1, 'end': len(code.splitlines()),
                          'source_sha256': hashlib.sha256(code.encode()).hexdigest(),
                          'text': code}]}


def prompt(case, representation):
    context = packet(case)
    protocol = ('Contract: ' + CONTRACTS[case.rsplit('-', 1)[0]]
                + ' Only valid inputs are in scope.\n'
                + RUBRIC.replace('one newly added Python verifier', 'one Python numerical function')
                .replace('what the verifier promises', 'what the function promises'))
    rendered = numbered_prompt(context, protocol)
    if representation == 'numbered-json':
        return rendered
    if representation != 'numbered-text':
        raise ValueError('unknown representation')
    prefix, encoded = rendered.rstrip('\n').rsplit('\n', 1)
    view = json.loads(encoded)
    segment = view['segments'][0]
    metadata = ''.join(f'{key}: {view[key]}\n' for key in ('target', 'completeness', 'qa_coverage'))
    metadata += 'segments:\n' + ''.join(f'{key}: {segment[key]}\n'
                                         for key in ('path', 'source_sha256', 'start', 'end'))
    return prefix + '\n' + metadata + 'numbered_text:\n' + segment['numbered_text']


def wire(model, case, representation):
    from family_calibration import PROFILES
    return json.dumps({**PROFILES[model],
                       'messages': [{'role': 'user', 'content': prompt(case, representation)}],
                       'stream': True, 'stream_options': {'include_usage': True},
                       'temperature': 1, 'top_p': .95,
                       'response_format': {'type': 'json_object'}}).encode()
