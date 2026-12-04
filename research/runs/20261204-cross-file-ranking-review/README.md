# Cross-file ranking context calibration

Issue #30, Session Search #391. Frozen plan commit 756983f1801e1a4f266d90aa9c6d4e062553318b.
Exact selected pure aggregation functions replayed on the unchanged
historical synthetic receipt. Old and corrected aggregates match their
respective archived JSON. Old recall at 5: 17 queries, 33 required,
11 hits, 4 complete; corrected: 16 queries, 32 required, 10 hits,
3 complete. Corrected matches independent archived audit across
72 metric cells (six arms, three cutoffs, four metrics).
Original verify/measure CI was not green; no marginal QA yield claim.

G adds unchanged independent audit source excerpt and fixture roster
metadata. B omits that appendix. Both use the same narrow reporting
contract; no Codex finding or corrected report provided. Same Super
High profile, no tools, no paid fallback. One selected historical pair,
not held out. Baseline execution logic is outside review scope.

Original G: COMPLETE, schema-valid, one confirmed historical
population-selection finding at line 137, no other finding.
2159 input, 9053 completion, 8595 reasoning, 11212 total tokens,
74.478 seconds.
Corrected G: INCOMPLETE, local TimeoutError 120.196 seconds, no
observed HTTP status, final answer, usage or billed cost.
Both B slots were not admitted; no retry.
Planned 4, recorded 2, complete 1, incomplete 1, unrecorded 2.
Sum of measured durations 194.674 seconds. Total token usage and
actual cost across attempts unknown. No valid B/G comparative effect.
This is the second recent calibration stopped at the corrected control
by the local response deadline; provider-side cause remains unknown.

Offline report verification PASS:
    python3 -B research/nemotron-reviewer/report_summary.py verify research/runs/20261204-cross-file-ranking-review/inputs.json research/runs/20261204-cross-file-ranking-review/report.json

Prior historical-report-scope baseline archive remains pending locally.
No product code, infrastructure or CI modifications.
