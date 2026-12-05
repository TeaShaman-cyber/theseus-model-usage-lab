# OpenRCA low-thinking output-budget intervention

Run 46466494912, exact head b7002ad0871451f3fcb7ec78e5807b0f759dfde4.
Same model, pinned source pair, prompt, evidence packet and output validator
as low-01; only output cap changed from 2048 to 8192. Four admitted
single requests, no retries, tools disabled, thinking enabled/low.
Added transport error class to receipt without retaining raw reasoning.
18 local tests PASS; keyless 46466276462 verified exact 8192 native wire,
exact-head keyless 46466494818 and both Sonar checks PASS.
Catalog HTTP200, model present.

| Case | Arm | HTTP | Finish | Prompt | Completion | Reasoning | Seconds |
|---|---|---|---|---:|---:|---:|---:|
| a | plain | 200 | length | 1705 | 8192 | 8192 | 44.133 |
| b | packet | 200 | length | 1877 | 8192 | 8192 | 45.655 |
| b | plain | 200 | TimeoutError | unknown | unknown | unknown | 55.416 |
| a | packet | 200 | length | 1866 | 8192 | 8192 | 116.736 |

All four exhibited reasoning fields. Three reported usage records allocate
the entire 8192 completion-token budget to reasoning. Both native sessions
terminated max-tokens; no accepted review in any arm. Plain b received
some reasoning then timed out. No correctness or accuracy estimate.
This reproduces the budget exhaustion of low-01 despite 4x cap, including
the repaired control. Increasing output budget alone has not resolved
the observed failure. Actual provider compliance with the semantic meaning
of low effort is not established by wire settings or reasoning fields.
Do not infer a general model limitation or a native-harness-specific cause.
The run failed its quality/termination gate.

Billing report 16:50:00Z to 16:57:00Z: three unique known token-pair matches,
same nonempty API Key field. Plain 3454.3118235886363 CAPS / 0.6096 RUB;
native 7286.6825575568186 CAPS / 1.2858 RUB. Matched total
10740.9943811454549 CAPS / 1.8954 RUB. Four same-key/model rows in window
sum 1.9248 RUB, fourth cannot be uniquely bound without usage from the
timed-out attempt. Exact experiment total UNKNOWN. No raw API key values
retained. Provider usage value, not necessarily invoice cash.
Intermediate report query failed, subsequent read succeeded.

Next: stop escalating output cap by default. Investigate actual gateway
routing and whether effort/budget controls are honored; use a very small
bounded positive/negative calibration task to separate provider thinking
behavior from long review prompt behavior. Consider evidence-first
deterministic checks and a separate bounded critique step only after
a reliable completion baseline. No additional inference in this iteration.
