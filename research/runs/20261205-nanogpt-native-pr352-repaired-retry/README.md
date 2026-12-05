# PR352 repaired control with transport recovery (#30)

Fresh independent repaired-head review. Identical repaired assignment and
source roster. Native scope feedback and opt-in transport retry candidate
at fd0f065; existing model, subscription admission and deadlines unchanged.
Physical attempts audited separately from logical turns. Known usage/cost
not conflated with unknown failed attempt usage/cost or account quota.
No replay of earlier failed session, no paid fallback or production change.
If no transport fault occurs, final completion is not evidence of live retry
recovery. Target-specific negative control and operational outcome scored
separately; do not pool with strict baseline. Launch after exact code CI.

## Terminal result

COMPLETED, 1389.023s, 30 logical/physical exchanges, 71/71 correlated
tools, two acknowledged scope denials, no transport retry required.
PARTIAL coverage: 599/915 target lines, 34 files, four additional
findings and six unresolved questions. Known input/quota 2383318,
reasoning 120640, reported costs zero. Exact source, wire and canonical
history verified; both telemetry exports HTTP 200. Target-specific
abstention PASS; additional findings independently unadjudicated.
Owner redirects to other models; no further DeepSeek runs now.
