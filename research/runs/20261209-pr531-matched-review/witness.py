"""Offline functional witnesses for the frozen experiment 079 source."""
import ast, json, math, pathlib, runpy, sys
from types import SimpleNamespace
root=pathlib.Path(sys.argv[1]).resolve()
sys.path.insert(0,str(root))
probe=runpy.run_path(str(root/'experiments/079-full-generation-generalization/probe.py'))
published=json.loads((root/'experiments/079-full-generation-generalization/result.json').read_bytes())
# Record batch sizes only, without networking or real matrices.
class Index:
    def __init__(self):self.batches=[]
    def _call(self,*args):return {}
    def _selected(self,*args):return {'a':{},'b':{}}
    def _verify_batch(self,keys,*args):
        self.batches.append(list(keys))
        return [{'text_sha':k} for k in keys]
index=Index()
expected={k:SimpleNamespace(spec=SimpleNamespace(intervals=range(200))) for k in ('a','b')}
probe['semantic_query_after_membership'](index,[1.]+[0.]*383,expected,'a'*64,limit=2)
# Only this pure helper and its literal constants are needed; the default
# interpreter lacks the unrelated OpenTelemetry import dependency.
namespace={}
for file,name in [('qdrant_index.py','MAX_BATCH'),('user2_windows.py','MAX_STREAM_WINDOWS')]:
    tree=ast.parse((root/'session_search'/file).read_text())
    node=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets))
    namespace[name]=ast.literal_eval(node.value)
node=next(n for n in ast.parse((root/'session_search/maxsim_index.py').read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='_batches')
exec(compile(ast.Module(body=[node],type_ignores=[]),'<pinned pure helper>','exec'),namespace)
reference=list(namespace['_batches'](['a','b'],expected))
assert index.batches==[['a','b']] and reference==[['a'],['b']]
# Independent integer-count calculation, not a call to an alternative LLM.
old=probe['exact_two_sided_binomial'](0,69)
exact=2/2**69
assert old>exact
actual={}
for name,row in published['paired'].items():
    d=row['top10_discordance'];n=d.get('semantic_only',0)+d.get('other_only',0);k=d.get('semantic_only',0)
    count=math.comb(n,k);p=sum(math.comb(n,i) for i in range(n+1) if math.comb(n,i)<=count)/2**n
    assert row['top10_exact_two_sided_p']==p
    actual[name]={'p':p,'both_missed':d.get('neither',0),'rank_ties':row.get('tie',0)}
row={'pair_key':'a'*64,'query_text_sha':'b'*64,'target_text_sha':'c'*64,'session_id':'s1','query_row_id':1,'target_row_id':2,'language':'RU','target_stratum':'short'}
panel={'schema':probe['PANEL_SCHEMA'],'status':'FROZEN_PRE_RANKING','selection':{'score_calls_before_freeze':0},'selected':[row]}
assert probe['validate_panel'](panel)==panel
try:probe['_summarize']([],0,0)
except ValueError as e:assert str(e)=='MACRO_STRATA'
else:raise AssertionError('missing strata accepted by summary')
many={**panel,'selected':[{**row,'pair_key':f'{i:064x}','session_id':f's{i}'} for i in range(25)]}
assert probe['validate_panel'](many)==many
# Four synthetic cases, one per stratum, all arms miss. Check actual tie semantics.
arms=('bm25_or','lexical_strict','lexical_recall','semantic_maxsim')
def arm():return {'hits':{f'top{k}':False for k in (1,3,5,10)},'rank_at_10':None,'reciprocal_rank_at_10':0.,'latency_ms':1.,'returned_source_bytes':0,'returned_groups':0}
cases=[{'language':s.split('/')[0],'target_stratum':s.split('/')[1],'arms':{a:arm() for a in arms}} for s in probe['STRATA']]
try:probe['_summarize'](cases[:1],0,0)
except ValueError as e:assert str(e)=='MACRO_STRATA'
else:raise AssertionError('missing stratum accepted by summary')
summary=probe['_summarize'](cases,0,0)
for v in summary['paired'].values():assert v['tie']==v['top10_discordance']['neither']==4
extra=sorted(set(published)-set(summary))
assert extra==['accepted_set_sha256','manifest_sha','matched_projection','panel','semantic_generation','semantic_source_generation']
print(json.dumps({'batch_probe':index.batches,'reference_batches':reference,'binomial_extreme':{'implementation':old,'integer_reference':exact,'ratio':old/exact},'published_comparisons':actual,'one_stratum_accepted':True,'25_rows_same_stratum_accepted':True,'empty_summary_rejected':True,'one_stratum_summary_rejected':True,'both_miss_tie_confirmed':True,'published_extra_fields':extra,'network_calls':0},indent=2))
