"""Independent behavior witness; run against an isolated exact PR259 source tree."""
import hashlib,json,os,pathlib,subprocess,sys,tempfile,unittest,io,inspect
from repository_review import read_manifest_sources
from pathlib import Path
plan=Path(sys.argv[1]);repo=Path(sys.argv[2]);p=json.loads(plan.read_bytes())
src=read_manifest_sources(repo,p["source"])
assert len(src)==301
node="/opt/node-v24.20.0-linux-x64/bin/node"
program=r"""
import {mergeExactTextGroups as merge} from './functions/grouping.mjs';
function attempt(f){try{return {value:f()}}catch(e){return {error:e.name,message:e.message}}}
function group(x){return {text:'same',representative:{},occurrence_count:1,occurrences:[x]}}
const tests={null_default:attempt(()=>merge(null)),null_explicit_limit:attempt(()=>merge(null,1)),undefined_default:attempt(()=>merge(undefined)),undefined_explicit_limit:attempt(()=>merge(undefined,1)),empty_default:attempt(()=>merge([])),omitted:attempt(()=>merge()),empty_explicit:attempt(()=>merge([],1)),null_occurrence:attempt(()=>merge([group(null)],1)),undefined_occurrence:attempt(()=>merge([group(undefined)],1)),string_occurrence:attempt(()=>merge([group('ab')],1)),number_occurrence:attempt(()=>merge([group(42)],1))};
console.log(JSON.stringify(tests));
"""
js=json.loads(subprocess.check_output([node,"--input-type=module","-e",program],cwd=repo))
assert js["null_default"]["error"]=="TypeError"
assert js["null_explicit_limit"]["message"]=="GROUPS_INVALID"
assert js["undefined_default"]["message"]=="GROUP_RESULT_LIMIT_INVALID"
assert js["empty_default"]["message"]==js["omitted"]["message"]=="GROUP_RESULT_LIMIT_INVALID"
assert js["empty_explicit"]["value"]==js["undefined_explicit_limit"]["value"]==[]
for k in ("null_occurrence","undefined_occurrence","number_occurrence"):assert js[k]["value"][0]["occurrences"]==[{}]
assert js["string_occurrence"]["value"][0]["occurrences"]==[{"0":"a","1":"b"}]
jstest=subprocess.run([node,"--test","functions/tests/grouping.test.mjs"],cwd=repo,text=True,capture_output=True,check=True)
sys.path.insert(0,str(repo))
from tests.test_corpus_search import build_two_session_corpus
from session_search.search import search_corpus_grouped_recall,_recall_candidate_rows
with tempfile.TemporaryDirectory() as td:
 corpus=build_two_session_corpus(Path(td),"copper compass")
 groups=search_corpus_grouped_recall(corpus,"copper compass",["dialogue","evidence"],2)
 keys=sorted(groups[0]["representative"])
 assert "score" in keys and "schema" not in keys and "backend_score" not in keys
 try:_recall_candidate_rows(None,"x",[],limit=10,session_id=None)
 except TypeError as exc:stale=str(exc)
 else:raise AssertionError("keyword unexpectedly accepted")
 assert "unexpected keyword argument 'limit'" in stale
suite=unittest.defaultTestLoader.loadTestsFromNames(["tests.test_corpus_search","tests.test_exact_text_grouping_conformance"])
log=io.StringIO();res=unittest.TextTestRunner(stream=log,verbosity=2).run(suite);assert res.wasSuccessful()
assert read_manifest_sources(repo,p["source"])==src
out={"source_files":len(src),"plan_sha256":hashlib.sha256(plan.read_bytes()).hexdigest(),"node_version":subprocess.check_output([node,"--version"],text=True).strip(),"python":sys.version,"grouping_sha256":hashlib.sha256(src["functions/grouping.mjs"].encode()).hexdigest(),"js":js,"js_test_output":jstest.stdout,"python_tests":res.testsRun,"python_test_output":log.getvalue(),"local_representative_keys":keys,"stale_keyword_error":stale,"signature":str(inspect.signature(_recall_candidate_rows)),"source_unchanged":True}
print(json.dumps(out,indent=2,ensure_ascii=False))
