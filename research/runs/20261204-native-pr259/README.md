# Practical native positive-control review (#30)

One user-authorized DeepInfra DeepSeek-V4.1-Flash-1017 session on public
Session Search PR #259, original head 9b5bf18 before the historical repair.
Native DSH 0.2.2-rc.5, Harness 900b52a. Native Git diff and verified read-only
head snapshot, no evaluator gold, later repair, review comments, bespoke
context projection, second model or fallback. All 301 Git blobs verified
and materialized. Exact input plan frozen in issue #30 before dispatch.
Initial read-only catalog probe failed at the transport layer; no admission
or process existed. Catalog recovered, then one session was admitted.

12 HTTP200/DONE exchanges, service success, native completion, 220.587s.
Provider cost estimate USD 0.01430034424, admission threshold USD 0.50
(not a hard billing cap); actual debit UNKNOWN. Input 490576, cached
442496, completion 28189 (reasoning 25873). All 12 request/response
digests, input identity, and terminal receipt independently checked.
21 files with verified read evidence. The full diff was supplied.
199/303 added/replaced head lines independently observed via read evidence;
104 unobserved are in the changed JSON fixture. 116/1356 target-file lines
unread. Coverage PARTIAL, not a certificate of complete review.

## Adjudication

1. functions/grouping.mjs:67: historical empty composition failure FOUND.
   Exact original and corrected function independently replayed on Node
   v18.19.1. Original default empty throws GROUP_RESULT_LIMIT_INVALID;
   corrected returns []; explicit zero throws and explicit one returns []
   on both. This agrees with existing archived Node v24.20.0 test replay
   (original suite 8/8; later regression suite original 8/9, corrected 9/9).
   Three historical checks passed before the original Codex observation.
   Historical evidence: CPU schema branch research/runs/20261204-historical-qa-gap.
2. session_search/search.py:173: additional independently reproduced
   candidate-budget saturation. Three synthetic matches in one session,
   two identical bodies and one distinct body. At final limit=2,
   candidate_budget=2/3/10 all return one group containing two occurrences.
   At final limit=3 and budget=10, two groups are returned. The original
   unfiltered-control assertion was wrong: its existing per-session cap
   also limits this fixture to two rows. Corrected witness explicitly records
   that outcome. Documentation states the explicit budget is independent of
   final limit, but also preserves the existing recall query. The observed
   behavior is confirmed; whether to change the per-session diversity policy
   or its contract remains an engineering decision. Do not count as a
   second unqualified defect or claim current main is affected.

No further model requests. No production modification or review publication
to target PR. Full target test suite not rerun. Raw custody remains private
on reviewer-lab under pr259-native-review-20261204. Aggregate contains
observed values, not a replay of private SSE. Small selected pair of
practical PRs does not establish Codex equivalence or future mean cost.
