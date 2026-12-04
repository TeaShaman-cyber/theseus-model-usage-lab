# Historical QA gap: empty exact-text grouping

Research #30; Session Search PR #259. Original revision
9b5bf18117a73636443b96dde6c82aec93e6da8d, corrected revision
864335c192621ea1307cf3a99b05c4a423124ddb.
Three original GitHub checks succeeded before the historical Codex finding.
See evidence.json for exact timestamps, source identity and native TAP output.

Offline replay on Node v24.20.0: original native tests pass 8/8 on both
revisions; later native regression suite passes 8/9 on the original and 9/9
on the corrected revision. This is a retrospective replay, not proof of
identical historical runtime or a reconstruction of every original CI job.

Four frozen no-tool Nemotron Super High observations completed, all schema
valid. Both original-source responses correctly identify the omitted-limit
empty-input defect (lines 67 and 69), with qa_known=false. Both corrected
responses give an empty findings array. The E arm contains only the eight
original passing test names/results; the subsequent regression failure and
Codex finding are not supplied. The contract does explicitly describe empty
input and omitted-limit behavior. One distinct historical defect beyond the
original deterministic QA, detected in two observations; not two defects.
No additional claims or unsupported findings in the four final answers.
The later deterministic regression test catches this same defect.

| Metric | B without QA | E with original QA |
|---|---:|---:|
| Prompt tokens | 2895 | 3163 |
| Reasoning tokens | 13300 | 15801 |
| Total tokens | 16493 | 19250 |
| Summed request seconds | 127.012 | 154.961 |

One purpose-selected historical example and its related corrected control;
one observation per cell. Not a held-out test, causal inference, proof of
novel discovery, or general reviewer parity. Training exposure unknown.
Actual currency charges unknown. No tools, no model-generated execution,
no production changes. Raw provider response bodies and reasoning traces
not retained; recorded digests cannot independently establish their contents.

## Offline reproduction

From repository root:
    python3 -B research/runs/20261204-historical-qa-gap/normalize.py
    python3 -B research/nemotron-reviewer/report_summary.py verify research/runs/20261204-historical-qa-gap/inputs.json research/runs/20261204-historical-qa-gap/report.json

The normalization checks frozen plan, source, prompt, request, admission,
final response identities and schema. The separate report replay reproduces
the aggregate usage. No inference is required for reproduction.
