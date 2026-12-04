# Matched native corrected-head control (#30)

One further native DeepSeek-V4.1-Flash-1017 session on public Session Search
PR #259, corrected head 864335c, original base 99bf0a2. Same Harness 900b52a,
native read-only tools, DeepInfra low/65536, original review instructions,
exact Git diff and verified source snapshot. All 301 blobs materialized.
No supplied historical reviewer comments, evaluator gold or previous model
answer. Plan frozen in issue #30 before dispatch. Continued within the
previously agreed USD 0.50 estimated admission threshold for this session
(not a hard billing cap). No retry, alternative model or deployment.

16 completed HTTP200/DONE exchanges, service success, 289.049 seconds.
Provider estimate USD 0.0169762656, actual debit UNKNOWN. Input 640060,
cached 595840, completion 37044 including reasoning 34956. All 16 wire
and response digests and terminal receipt independently checked. One
transient VM control-plane read failure recovered on status readback;
no second launch. 17 files observed, all 1363 lines in seven changed files
read, including all 310 added/replaced head lines. Overall PARTIAL because
four unresolved questions remain. Source unchanged.

## Paired adjudication

Original session: historical empty-merge defect reported at grouping.mjs:67.
Corrected session: no empty-merge finding, matching the prior independent
old/fixed witness. This is target-specific abstention, not a clean verdict.
Both sessions report the same candidate-budget saturation at search.py:173.
The source blob, relevant documentation and test file are identical across
the pair. The existing synthetic SQLite witness establishes the behavior;
the intended per-session policy and exact fix are unresolved. Count this as
one repeated behavior, not two additional confirmed defects.

The historical Codex P2 comment on original #259
(discussion_r4527997302) reports precisely the empty-merge behavior.
The two DeepSeek sessions agree with that specific finding and repair;
no matched Codex execution was performed. The corrected session additionally
raises four explicit unresolved questions, including per-session policy,
tie determinism test coverage and unspecified upper budget bound. No claim
that these are independently proven defects.

Combined three practical sessions: provider estimate USD 0.04633043688.
Selected cases, one observation per head, possible training exposure and
natural stochastic variability. No population-level recall/precision or
economic parity claim. Keep research separate from production QA. No new
runner abstraction or target repository changes. Raw custody retained
privately in reviewer-lab under pr259-corrected-native-20261204.
