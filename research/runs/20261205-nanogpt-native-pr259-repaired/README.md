# NanoGPT native repaired-head control (#30)

First negative control in the accepted qualification pilot. Same native
DSH, canonical reasoning field, NanoGPT subscription-only model, low
effort, tools, output and deadline settings as the completed canonical
original-head run. Exact repaired historical head, original base, newly
frozen source roster and native diff. Fresh isolated session; no previous
answer or evaluator gold in the assignment. No automatic retry or paid
fallback. Primary outcome: does not report the repaired empty-merge
defect; independently adjudicate any other findings. Full changed-file
read coverage is not a certificate of semantic correctness. Preserve
private custody until result verification, retain safe Git aggregates.

## Observed result

COMPLETED, 17/17 streams, native exit 0, 627.309s runner duration.
38 correlated tool calls/results, 22 files, 3,148 independently observed
source lines, 1,295/1,363 changed-file lines (68 unread).
Input/quota delta 765,065, cache 711,936, completion 52,091, reasoning
49,352. All 17 reported costs zero. All source and per-turn capture hashes
and exact canonical reasoning history verified, no identical call repeats.
Grafana and Langfuse export HTTP 200.

Target-specific negative control PASS: no finding alleges the repaired
empty-merge defect. Independent Node 24.20.0 replay confirms default empty
and explicit limit 1 return [], explicit limit 0 still throws.
Not an overall clean verdict: native coverage PARTIAL, three findings
and three unresolved questions.

- search.py:170: explicit lower bound is implemented and deliberately
  tested. Documentation describes candidate_budget as independent of
  final limit. Real contract wording tension, not a confirmed functional
  defect; independence does not necessarily mean absence of constraints.
- grouping.mjs:91: Node replay confirms null occurrence turns into an
  empty object. Malformed-input validation obligation remains unresolved.
- experiments/011-local-candidate-policy/README.md:14: stale limit keyword
  independently verified against AST signature, actual benchmark uses
  positional arguments. Confirmed documentation mismatch.

Same target-specific discrimination as earlier matched DeepInfra pair.
Two successful canonical NanoGPT native sessions so far, not a population
reliability estimate. Combined input 1,483,187; reported incremental
cost zero. No target code changes, new inference during adjudication,
or production gating.
