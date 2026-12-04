# Historical functional review: current QA evidence

Research issue #30. Frozen plan commit 9f35f713b80ea07c1a0a84a8bc0a13bd128c6f2f.
All six planned no-tool Nemotron Super High observations completed. Provider
profile unchanged: temperature 1, top_p 0.95, max_tokens 131072, JSON mode.
B = no QA appendix; E = only exact-revision, scoped native test outcomes.
Each case uses identical source and contract in B and E. Order B/E, E/B, B/E.

## Findings and measurements

| Case | Native test | B total tokens | E total tokens |
|---|---|---:|---:|
| Historical defective Grafana panel #413 | FAIL (target count) | 2171 | 3163 |
| Fixed Grafana panel #413 | PASS | 1597 | 1554 |
| Dreaming Worker #153 outcome aggregation | PASS | 12152 | 10101 |
| Total | | 15920 | 14818 |

B/E reasoning tokens 12067/11104, prompt tokens 3176/3280,
summed request seconds 103.889/110.431. These are provider-reported tokens
and request durations, not measured compute or actual charges.
No paid route was used; billing was not reported.

Both panel-a responses identify the one historical defect (two manifestations).
Both panel-b responses abstain correctly. Summary-c B has two refuted claims
about missing accumulation in omitted lines and one conditional empty-dataset
concern. Summary-c E abstains and explains the contract. No distinct additional
confirmed defect beyond deterministic QA. See adjudication.json for exact
scope and qualifications.

The native dashboard test is the fixed-revision test replayed retrospectively
on both source revisions, not a reconstruction of original pre-fix CI.
Only the specified native test was run per case. No live TraceQL query,
production service access, external dataset execution or new mutation of
product code. Archived full replay evidence is historical and was not rerun.

This is a small, selected, non-independent historical cohort; one sample per
cell. The source contract includes the quantile function arity. The comparison
does not establish causality, model parity, production review readiness or a
general token savings rate. The omitted aggregation context is a separate
source-sufficiency limitation. No claim that a scoped PASS proves correctness.

## Offline reproduction

From repository root, use the same archived files:

    python3 -B research/runs/20261204-historical-functional-qa/normalize.py
    python3 -B research/nemotron-reviewer/report_summary.py verify research/runs/20261204-historical-functional-qa/inputs.json research/runs/20261204-historical-functional-qa/report.json

The normalized inputs and report reproduce exactly. Admission identities,
prompt/source/wire hashes and final-answer hashes are checked. Raw provider
bodies and reasoning traces were not retained: their recorded digests are
not independently replayable. Semantic adjudication is separate from the
usage report. run_one.py documents the bounded original experiment; it is
not required for reproduction and should not be rerun on these completed
admissions. No new model requests are needed.
