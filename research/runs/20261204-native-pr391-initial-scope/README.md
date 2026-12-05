# Native positive functional control with scope guidance (#30)

Initial PR391 head d913a5a, full seven-file diff against ead4087.
The ranking_probe.py blob is identical to the later Codex-reviewed
a8517c1, but surrounding source and evidence differ: not a matched
Codex execution. All 410 text files verified and materialized. Same
native DSH 0.2.2-rc.5 / Harness 900b52a, DeepInfra 1017 low/65536 and
unchanged relay. Proactive scope guidance as DW153, functional and
reporting correctness only. Historical later findings and repair
withheld. Plan frozen in issue #30 before dispatch; one session, no retry.

15 HTTP200/DONE exchanges, service success, 381.056s. 35/35 relative
path tool calls, no scope rejection, 16 files read. 360/386 target lines
observed; the 26-line requirements file was not observed by read
evidence. The result is PARTIAL, with five unresolved statements.

## Adjudication

1. Correctly identifies inclusion of exact control in all-language
   aggregate at ranking_probe.py:137, matching one later Codex finding.
   Numerical claim is wrong: the model said 17/17 vs 16/16 queries/required
   IDs, but there are two required IDs per ordinary query. Actual totals
   are 17/33 vs 16/32. Credit detection, not quantitative accuracy.
2. Independently confirmed additional reporting gap: README lines
   19-20 require separate absent-control noise quantification, but
   summarize returns en/ru/all and filters out empty gold. The raw
   receipt still contains the absent row, so evidence is retained,
   not separately summarized. On the archived receipt, at k=5 dense,
   hybrid and hybrid_cross return five noise rows each, strict, recall
   and lexical_cross zero. Later independent audit is not part of the
   initial snapshot.
3. Missed the second later Codex functional finding: failed baseline003
   does not invalidate the ranking report. Independent replay of the
   original pure summarize with synthetic baseline overall FAIL accepts
   it; corrected 1d1c70c raises baseline003 control failed. The actual
   historical receipt has baseline PASS. This is a failure-handling gap,
   not an observed failed historical baseline.

Independent replay of exact selected pure aggregation functions from
d913a5a and 1d1c70c on the pinned a8517c1 receipt reproduced both archived
summary JSON values. First extraction omitted the corrected function's
require_baseline dependency; corrected the evaluator and repeated the
offline check. All three original rank/fusion/metrics tests pass in
an isolated exact-source extraction. No original full workflow replay,
weight download or inference by evaluator. Unresolved dependency,
platform, model artifact and schema questions are not promoted to
confirmed defects. The original source includes the expected local
CPU run procedure; the test does not require resolving every external
runtime assumption to adjudicate the two reported functional findings.

All request/response hashes checked, source unchanged. Estimated session
USD 0.024430126. Nine-session token totals exactly match the current
December DeepInfra billing group reporting USD 0.12, versus combined
estimates USD 0.1210367816. Aggregate reconciliation, not exact per-run
invoice charges. Raw evidence retained privately in reviewer-lab.

Two historical known findings in this source, one detected and one
missed; one additional reporting gap confirmed. Not a population-level
recall or causal instruction-effect estimate. No change to enforcement,
Harness or production QA. No claim that original CI was green.
