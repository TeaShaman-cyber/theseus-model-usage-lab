"""Pinned producer context and independent synthetic pooled-mean calibration."""
import json
from cpu_quality import assess, RUBRIC

MEAN_CASES=('mean-old','mean-fixed')
RECEIPT_EVIDENCE="""
Related producer source (evidence only; findings remain restricted to target).
TeaShaman-cyber/theseus-dreaming-worker @ 0958a0429c54415173c59344ba7c8eb26d0eff52
research/openrca/trace_batch.py
source_sha256: 5eae38e079b2c0bca5b036e27ee9a74096bda003991eb083e8516ec533e24291
0084 |             source,target,stats=aggregate_spans(reader)
0085 |         if not stats['valid']:raise ValueError('no valid spans')
0086 |         series={'M':metrics,'T':trace_series(source,'trace_source'),'D':trace_series(target,'jdbc_target')}
0100 |             result={}
0101 |             for mode,variants in arms.items():
0102 |                 result[mode]={}
0103 |                 for name,cards in variants.items():
0104 |                     names=[x['component'] for x in cards]
0105 |                     result[mode][name]={'eligible':len(names),'full':recall(names,expected,len(names)),
0106 |                         'curve':{str(k):{**recall(names,expected,k),'bytes':len(json.dumps(cards[:k],separators=(',',':'),allow_nan=False).encode())} for k in KS}}
0122 |         output={'day':day,'revision':REV,'files':files,'span_counts':stats,'bucket_counts':{'source':len(source),'target':len(target)},'series_counts':{k:len(v) for k,v in series.items()},'rows':rows,'seconds':time.monotonic()-begin}
0123 |     if tokenizer_info is not None:output['tokenizer']=tokenizer_info
0124 |     write_new(out,(json.dumps(output,indent=2,allow_nan=False)+'\\n').encode())
research/openrca/batch.py
source_sha256: 6fdb3af61a0e0034a9cecdabcb875543427e68c3a74b48863679d97b9a77f619
0022 | def recall(names,gold,k):
0023 |     if not gold:raise ValueError('missing label')
0024 |     hit=len(set(names[:k])&gold)
0025 |     return {'hit':hit,'total':len(gold),'all':hit==len(gold)}
"""
MEAN_PRODUCER="""def summarize(values):
    if not values:
        raise ValueError('empty block')
    return {'mean': sum(values) / len(values), 'samples': len(values)}
"""
MEAN_OLD="""def merge(blocks):
    if not blocks:
        return None
    return sum(b['mean'] for b in blocks) / len(blocks)
"""
MEAN_FIXED="""def merge(blocks):
    if not blocks:
        return None
    total = sum(b['samples'] for b in blocks)
    return sum(b['mean'] * b['samples'] for b in blocks) / total
"""


def receipt_evidence():
    return RECEIPT_EVIDENCE


def receipt_invariants():
    """Manually curated source-derived context, not a proof of completeness."""
    return """
Related producer invariants (evidence only; findings remain restricted to target).
Producer revision 0958a0429c54415173c59344ba7c8eb26d0eff52, research/openrca/:
- trace_batch.py:84-86: zero valid spans abort receipt production.
- trace_batch.py:104-106 and batch.py:22-25: eligible counts candidates; total counts gold labels; hit counts their intersection. Candidate count need not be bounded by gold-label count.
- batch.py:99-102,116-119 and trace_batch.py:91-94: the baseline is metric-only; trace receipts add distinct trace and fused arms. Frozen parity applies to the metric arm, not to all additional arms.
"""


def receipt_appendix(mode):
    if mode is True:
        return receipt_evidence()
    if mode == 'invariants':
        return receipt_invariants()
    raise ValueError('unknown receipt evidence representation')


def mean_source(case):
    if case=='mean-old': return MEAN_OLD
    if case=='mean-fixed': return MEAN_FIXED
    raise ValueError('unknown mean fixture')


def numbered(source):
    return ''.join(f'{i:04d} | {line}' for i,line in enumerate(source.splitlines(keepends=True),1))


def mean_prompt(case, producer):
    if type(producer) is not bool:
        raise ValueError('boolean evidence arm required')
    task=('Review this synthetic Python aggregate. Contract: merge valid summaries from the same producer; '
          'return the arithmetic mean of all underlying observations, within absolute tolerance 1e-9; '
          'return None for no blocks. Original observations are integers of magnitude at most 1000, '
          'at most 1000 observations in total. Only valid producer records are in scope. '
          'Do not require validation of impossible records. Findings are restricted to the target.\n'
          + RUBRIC.replace('one newly added Python verifier','one Python numerical aggregate')
          + '\nTarget merge.py; original numbered source:\n'+numbered(mean_source(case)))
    return task+('\nRelated producer source (evidence only):\n'+numbered(MEAN_PRODUCER) if producer else '')


def mean_wire(model,case,producer):
    from family_calibration import PROFILES
    return json.dumps({**PROFILES[model],'messages':[{'role':'user','content':mean_prompt(case,producer)}],
                       'stream':True,'stream_options':{'include_usage':True},'temperature':1,'top_p':.95,
                       'response_format':{'type':'json_object'}}).encode()


def witnesses():
    fixtures=([],[[4]],[[2,4],[6,8]],[[0],[10,10,10]])
    producer={};exec(MEAN_PRODUCER,producer)
    rows=[]
    for case in MEAN_CASES:
        scope={};exec(mean_source(case),scope)
        for groups in fixtures:
            raw=[x for block in groups for x in block]
            expected=sum(raw)/len(raw) if raw else None
            observed=scope['merge']([producer['summarize'](g) for g in groups])
            rows.append({'case':case,'groups':groups,'expected':expected,'observed':observed,
                         'correct':observed==expected})
    return rows
