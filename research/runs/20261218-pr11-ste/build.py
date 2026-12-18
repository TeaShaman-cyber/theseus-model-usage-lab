from pathlib import Path
import json, hashlib, shutil
D=Path(__file__).resolve().parent
P=D.parent/'20261218-pr11-memory'
assert hashlib.sha256((P/'plan.json').read_bytes()).hexdigest()=='5b0b81d52c2c554ebb0fcf687a96ae23ca337380c08537d92d91b83021f2c6bd'
plan=json.loads((P/'plan.json').read_bytes())
original=plan['assignments']['A']
archive=plan['assignments']['B'][len(original):]
header, diff=original.split('diff --git',1)
schema=header[header.index('{"findings"'):header.index('. Use empty')]
task="""Check this patch for new functional defects.
The read-only files show the exact proposed revision.
Use read, grep and glob to examine the changed source files.
Examine the tests.
Examine the applicable documentation.
Use archive material only as evidence.
Report only defects that you can reproduce.
Identify uncertainties separately.
Do not add requirements.
Give the result in JSON only.
Do not use Markdown.
Use an empty array if there are no items.
"""+schema+"\ndiff --git"+diff
memory=archive.split('## Bounded')[0]+"""Bounded evaluator
Make a distinction between a path that reaches RETURN and an incomplete prefix.

Reason
Research #155 used Ghidra 12.2 in a controlled test.
The emulator can write to the stack before an unsupported trap userop stops the emulator.
This stop is not a normal return.
This stop is not an atomic rollback.
The evaluator keeps the block history and the logical reads after an early stop.
The evaluator gives only one status string.
Callers must use different status values to determine if the CFG reached RETURN.

Intended rule
Add an explicit path_outcome property.
Get path_outcome from status.
If status is RETURN or UNKNOWN_RETURN, set path_outcome to RETURN_REACHED.
For all other status values, set path_outcome to INCOMPLETE.
Keep the detailed status to show the stop reason or the availability of the value.
Keep history and reads available for incomplete results.
This rule applies only to bounded abstract CFG evaluation.
The evaluator does not model writes, trap delivery, handler entry, rollback, hardware execution or physical transactions.

Acceptance
Use a regression test to verify that a known return and an unknown-valued return both reach RETURN.
Use a synthetic LOAD before an unsupported operation.
Verify that the result is INCOMPLETE.
Verify that the result keeps the prefix blocks and reads.
Verify that a block budget stop gives INCOMPLETE.
Do not change the existing evaluator and fusion contracts.
Before promotion, verify that canonical QA, strict type checks and lint checks pass.
Verify the property test results and applicable mutation test results before promotion.
Verify the required hosted checks and review evidence for the exact revision before promotion.
Add the explicit boundary to the QA documentation.
Read the merged source again.

Do not add a runtime dependency.
Do not add a provider adapter.
Do not add a hardware action.
Do not add a mandatory reviewer check."""
assert archive.startswith('\nHistorical') and '## Bounded' in archive
models=plan['models']
models.update(ergo='amazon/ergo-1.0',m4='mistralai/mistral-small-4-119b-2603:thinking',m32='mistralai/mistral-small-3.2-24b-instruct')
arms={a+b:t+m for a,t in [('O',original),('S',task)] for b,m in [('0',''),('O',archive),('S',memory)]}
assert arms['OO']==plan['assignments']['B']
for s in (task.split(schema)[0],memory):
 for line in s.splitlines():
  assert len(line.split())<=20,line
seq=['O0','SS','SO','OS','OO','S0']
keys=['ergo','m4','m32','new','glm','deepseek']
plan.update(assignments=arms,assignment_sha256={k:hashlib.sha256(v.encode()).hexdigest() for k,v in arms.items()},order=[[k,seq[(i+j)%6]] for i,k in enumerate(keys) for j in range(6)])
(D/'plan.json').write_text(json.dumps(plan,indent=2))
for n in ('repository_review.py','repository_relay.py'):
 s=(D/'harness'/n).read_text()
 ids=repr(tuple(models[k] for k in keys[:3]))
 s=s.replace('(KIMI_MODEL, MIMO_MODEL, GLM_MODEL)', '(KIMI_MODEL, MIMO_MODEL, GLM_MODEL, *'+ids+')')
 if n=='repository_relay.py':
  s=s.replace('if body["model"] == MIMO_MODEL:', 'if body["model"] == "mistralai/mistral-small-3.2-24b-instruct":\n                    body.pop("reasoning_effort",None)\n                if body["model"] == MIMO_MODEL:')
 (D/'harness'/n).write_text(s)
s=(D/'continue_series.py').read_text().replace('synthetic arithmetic fixture','historical PR11 snapshot')
s=s.replace('model==GLM_MODEL','model in (GLM_MODEL,"amazon/ergo-1.0")').replace('else: assert model in (NANO_MODEL,GLM_MODEL)','else: assert model in '+repr(tuple(models.values())))
s=s.replace('for i in range(index):','for i in range(index-index%6,index):').replace('key!="glm"','key in ("deepseek","new")')
s=s.replace('    patch.chmod','''    window={"m4":262144,"m32":128000,"ergo":1000000}.get(key,1048576)
    patch.write_text(patch.read_text().replace("contextWindow: 1048576","contextWindow: "+str(window)))
    patch.chmod''')
(D/'run.py').write_text(s)
s=(P/'summarize.py').read_text().replace("b['reasoning_effort']==('high' if key=='glm' else 'low')","b.get('reasoning_effort')==dict(new='low',deepseek='low',glm='high',ergo='high',m4='high',m32=None)[key]").replace("'quota_delta',","")
(D/'summarize.py').write_text(s)
