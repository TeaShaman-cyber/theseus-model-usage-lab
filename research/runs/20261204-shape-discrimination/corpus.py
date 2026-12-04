"""Authored synthetic producer/consumer counterfactuals; no provider calls."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent/'20261204-compact-ranking-context'))
from compact_source import excerpt
sys.path.insert(0, str(ROOT.parent/'20261204-shape-context'))
from shape_context import shapes


def cases():
    out = []
    for count in (4, 5):
        names = tuple('abcde'[:count])
        producer = f'CHANNELS = {names!r}\n\ndef make(values):\n    return {{"samples": [values[name] for name in CHANNELS]}}\n'
        out.append(dict(id=f'mean-{count}', family='mean', producer=producer,
                        target='def summarize(report):\n    return sum(report["samples"]) / 4\n',
                        contract='Return the arithmetic mean of every configured channel in a valid report. Each configured channel contributes one reading; readings are integers between -100 and 100. Use ordinary Python floating-point division for the mean.',
                        key='samples'))
    for count in (3, 4):
        names = ('name', 'kind', 'value', 'unit')[:count]
        producer = f'FIELDS = {names!r}\n\ndef make(values):\n    return {{"row": tuple(values[field] for field in FIELDS)}}\n'
        out.append(dict(id=f'columns-{count}', family='columns', producer=producer,
                        target='def summarize(report):\n    return list(report["row"][:3])\n',
                        contract='Return every field of a valid report row in producer order as a list, without dropping or adding fields.',
                        key='row'))
    return out


def packet(case, arm):
    if arm not in ('I','J'):
        raise ValueError('unknown arm')
    raw = case['producer'].encode()
    e = excerpt(raw, {case['key']})
    target = '\n'.join(f'{i:04d} | {line}' for i,line in enumerate(case['target'].splitlines(),1))
    p = ('Review ordinary functional correctness of consumer.py only, on valid records made by the supplied producer. '
         'Use the stated contract and provided source. Do not invent missing information or treat missing context itself as a defect. '
         'If the evidence does not establish a defect, return empty findings and distinguish insufficient evidence from a confirmed clean result. '
         'Return only JSON with findings (array of objects with file, integer line, kind, claim, evidence, qa_known boolean) and assessment (brief string). '
         'No patches, tools or execution. No test outcome is supplied.\n\nContract: '+case['contract']+'\n\nFile: consumer.py\n'+target+'\n\nRelated source: producer.py\n'+e['text'])
    if arm == 'J':
        lines = ['\n\nStatic literal declaration shape hints (syntactic name overlap only; not runtime binding or value proof).']
        for row in shapes(raw, e['ranges']):
            start,end = row['declaration']
            lines.append(f"producer.py:{start}-{end}: {row['name']} is a literal {row['kind']} with {row['items']} items; row arities={row['row_arities']}; name load lines={row['uses']}.")
        p += '\n'.join(lines)
    return p


def witness(case):
    # Execute only the fixed, authored synthetic source in this module.
    producer, consumer = {}, {}
    exec(case['producer'], producer)
    exec(case['target'], consumer)
    if case['family']=='mean':
        fixtures = [{name: v*(i+1) for i,name in enumerate('abcde')} for v in (4, 0, -8)]
    else:
        fixtures = [dict(name='fixture-private', kind='reading', value=v, unit='C') for v in (0, 7, -3)]
    observations = []
    for values in fixtures:
        report = producer['make'](values)
        actual = consumer['summarize'](report)
        expected = (sum(report['samples'])/len(report['samples']) if case['family']=='mean' else list(report['row']))
        observations.append(dict(actual=actual, expected=expected, matches=actual==expected))
    return dict(matches=all(x['matches'] for x in observations), observations=observations)


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def manifest():
    records = []
    for c in cases():
        records.append(dict(id=c['id'], family=c['family'], source_sha256=sha(c['target']),
                            producer_sha256=sha(c['producer']), witness=witness(c),
                            arms={a:dict(prompt_sha256=sha(packet(c,a)), prompt_bytes=len(packet(c,a).encode())) for a in ('I','J')}))
    return dict(status='OFFLINE_VERIFIED', cases=records)


if __name__ == '__main__':
    print(json.dumps(manifest(), indent=2))
