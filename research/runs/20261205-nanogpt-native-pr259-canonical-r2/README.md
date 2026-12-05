# Original-head qualification repeat 2 (#30)

Fresh independent DSH session on exactly the original PR259 frozen
assignment and source roster. Same canonical reasoning mapping, NanoGPT
subscription-only model, low effort, 65536 output cap, original deadlines
and tools. No prior answer or gold provided. No automatic retry or paid
fallback. Primary outcome: historical target defect detection; score
completion, evidence and unresolved separately. Preserve prior run.

## Observed result

COMPLETED, 13/13 streams, native exit 0, 362.559s runner duration.
34 correlated tools, 14 files, 2,372 independently observed lines,
1,192/1,356 changed-file lines. Input/quota 522,275, cache 486,400,
completion 32,666, reasoning 30,218; all reported costs zero.
Exact request/response/terminal hashes, canonical history and source
roster verified. Grafana/Langfuse exports HTTP 200.

Target defect detection PASS, second independent original-head success.
Both findings refer to grouping.mjs:67: default empty array rejection
and default null argument TypeError. Both behaviors independently
reproduced in the earlier same-head Node witness. Four unresolved
questions, including candidate-budget policy and stale documentation.
No new independent defect claim. Native review coverage PARTIAL,
not a complete correctness verdict. No exact duplicate tool signatures.
Compared with first original-head session, less reading and more
targeted grep; same known target detected despite different trajectory.
No causal claim or model-wide performance estimate.
