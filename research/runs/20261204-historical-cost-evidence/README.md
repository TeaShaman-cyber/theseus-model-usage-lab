# Historical reported-cost evidence review

Research #30; Dreaming Worker PR #91. Frozen original and corrected revisions
and three successful original CI checks before the historical Codex finding
are recorded in evidence.json. This is a retrospective, scoped study of
ordinary research-data validation, not a billing audit.

The isolated exact response-cost assertions accept all 18 archived numeric
zero values on both revisions. The later native predicate cases expose six
incorrect decisions in the original (8/14 correct), versus 14/14 correct in
the corrected revision. replay.mjs reproduces these scoped checks on Node
v24.20.0. No complete verifier replay is claimed.

All four frozen Super High no-tool requests completed and were schema-valid.
Both original responses identify the historical coercion defect; neither
corrected response repeats it. One further local consistency gap is confirmed:
the producer rejects empty pricing data, whereas the offline verifier's
catalog assertion accepts it. The original B response explicitly reports this;
the original E missing-field claim is only partly supported because no
mandatory pricing key set is established. The corrected control is corrected
for the historical target, not a fully clean negative control. Three claims
about rejection diagnostics do not establish contract violations. See
adjudication.json and catalog-check.json.

| Metric | B without QA | E with QA |
|---|---:|---:|
| Prompt tokens | 920 | 1018 |
| Reasoning tokens | 9987 | 10452 |
| Total tokens | 11509 | 12105 |
| Summed request seconds | 114.068 | 129.367 |

E supplies the same original-assertion replay on 18 recorded numeric zeros,
not full CI or later regression results. The stated contract reconstructs
explicit-zero representation using the historical catalog check and repair.
One sample per cell; selected historical example; no general reviewer parity
or causal claim. Actual charges and training exposure unknown. Raw provider
bodies and reasoning traces were not retained, only final answers and
provider-reported token counts. Additional local gap confirmed on historical
source only; complete verifier behavior, current main and actual billing not
established. No product modifications or model-generated execution.

## Offline reproduction

From repository root, no inference is needed:
    python3 -B research/runs/20261204-historical-cost-evidence/normalize.py
    python3 -B research/nemotron-reviewer/report_summary.py verify research/runs/20261204-historical-cost-evidence/inputs.json research/runs/20261204-historical-cost-evidence/report.json

The frozen source, prompt, wire, admission and final-answer identities are
checked by normalization. The separate report replay checks aggregate usage.
