"""Descriptive matched comparison of rounds 1–4, no inference or source execution."""
from pathlib import Path
import collections
import hashlib
import json
import statistics

ROOT = Path(__file__).resolve().parent
COHORTS = ('20261202-quixbugs-review','20261203-fresh-math-review','20261203-round4-math')
MODELS = ('super','lightning')

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def summarize(rows):
    return {
        'pairs': len(rows),
        'totals': {m: {k: round(sum(r[m][k] for r in rows),3)
                       for k in ('tokens','prompt','reasoning','seconds','strict')}
                   for m in MODELS},
        'super_lower_tokens': sum(r['super']['tokens'] < r['lightning']['tokens'] for r in rows),
        'equal_tokens': sum(r['super']['tokens'] == r['lightning']['tokens'] for r in rows),
        'median_lightning_super_token_ratio': statistics.median(r['lightning']['tokens']/r['super']['tokens'] for r in rows),
        'super_lower_seconds': sum(r['super']['seconds'] < r['lightning']['seconds'] for r in rows),
    }

def main():
    pairs=[]; incomplete=[]; unmatched=[]; sources={}
    scheduled=collections.Counter(); complete=collections.Counter()
    strict=collections.Counter(); correct=collections.Counter()
    completed_tokens=collections.Counter()
    for name in COHORTS:
        path=ROOT.parent/name/'terminal.json'
        sources[str(path.relative_to(ROOT.parent))]=digest(path)
        t=json.loads(path.read_text())
        assert t['status']=='COMPLETE'
        bycase=collections.defaultdict(dict)
        for x in t['rows']:
            assert x['custody_verified']
            p=x['plan']; m=p['model']
            assert m in MODELS and m not in bycase[p['case']]
            bycase[p['case']][m]=x
            scheduled[m]+=1
            if x['completed']:
                assert hashlib.sha256(x['answer'].encode()).hexdigest()==x['final_sha256']
                complete[m]+=1
                strict[m]+=int(x['quality']['accepted'])
                completed_tokens[m]+=x['usage']['total_tokens']
            else:
                incomplete.append({'cohort':name,'id':p['id'],'outcome':x['outcome'],'usage':x.get('usage'),'seconds':x.get('seconds')})
        for v in t['summary']:
            correct[v['model']]+=v['correct_target_verdict']
        for case,d in sorted(bycase.items()):
            assert set(d)==set(MODELS)
            s,l=d['super'],d['lightning']
            assert s['plan']['prompt_sha256']==l['plan']['prompt_sha256']
            assert s['plan']['source_sha256']==l['plan']['source_sha256']
            if not (s['completed'] and l['completed']):
                unmatched.append({'cohort':name,'case':case,'completed':{m:d[m]['completed'] for m in MODELS}})
                continue
            pairs.append({'cohort':name,'case':case,'prompt_sha256':s['plan']['prompt_sha256'],
                         'source_sha256':s['plan']['source_sha256'],
                         **{m:{'tokens':x['usage']['total_tokens'],'prompt':x['usage']['prompt_tokens'],
                               'reasoning':x['reasoning_tokens'],'seconds':x['seconds'],'strict':x['quality']['accepted'],
                               'final_sha256':x['final_sha256']} for m,x in d.items()}})
    assert dict(scheduled)=={'super':52,'lightning':52}
    assert dict(complete)=={'super':52,'lightning':50}
    assert correct==complete
    assert dict(strict)=={'super':51,'lightning':49}
    assert dict(completed_tokens)=={'super':236639,'lightning':758650}
    assert len(pairs)==50 and len(incomplete)==2 and len(unmatched)==2
    total=summarize(pairs)
    assert total['super_lower_tokens']==total['super_lower_seconds']==50
    assert total['totals']['super']['tokens']==214311
    assert total['totals']['lightning']['tokens']==758650
    assert total['totals']['super']['prompt']==total['totals']['lightning']['prompt']==31095
    result={'status':'DESCRIPTIVE_MATCHED_SYNTHESIS_ROUNDS_1_TO_4',
            'sources_sha256':sources,'all_admitted':{'planned':dict(scheduled),'completed':dict(complete),
                'correct_target_verdict':dict(correct),'strict':dict(strict),'completed_tokens':dict(completed_tokens)},
            'incomplete':incomplete,'excluded_from_matched_only':unmatched,'matched':total,
            'by_cohort':{c:summarize([r for r in pairs if r['cohort']==c]) for c in COHORTS},
            'ratios_of_matched_sums':{k:total['totals']['lightning'][k]/total['totals']['super'][k]
                                      for k in ('tokens','reasoning','seconds')},
            'pairs':pairs,
            'limitations':['Correct target verdict counts are read from archived, adjudicated terminal summaries; this script does not perform new semantic review.',
                           'Fifty pairs are matched by exact prompt and source hashes, not independent random samples; correlated families and variants.',
                           'Two Lightning budget-exhausted attempts have missing token and duration measurements; excluded from matched analysis only, retained in admitted denominators. Do not assume zero cost.',
                           'Reported token counts and summed request durations reflect specific serving profiles, including different generation budgets; not hardware compute, real currency cost, or wall-clock parallel throughput.',
                           'Different semantic acceptance rubrics across cohorts are not collapsed into a single score. Round5 excluded because not terminal. No causal claim or model training inference.']}
    print(json.dumps(result,sort_keys=True,indent=2))
if __name__=='__main__':main()
