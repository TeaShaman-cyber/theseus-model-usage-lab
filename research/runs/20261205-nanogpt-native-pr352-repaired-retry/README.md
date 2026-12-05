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
