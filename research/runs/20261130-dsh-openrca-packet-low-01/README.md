# OpenRCA matched low-thinking calibration

Run 46464681124, exact head e278805219a6c1d0d776e159427f6ff1a962ee57.
Same source hashes, evidence packet, prompt, output validator, model and
2048 output cap as packet-01. Four single-call arms, no retry. Requested
thinking enabled and reasoning_effort low; both controls verified at relay
and independently in keyless run 46464412791 (off/low native wire receipts).
Exact-head keyless 46464681055 SUCCESS, both Sonar checks SUCCESS.
17 local tests passed. Official current DeepSeek docs specify low/high/max:
https://api-docs.deepseek.com/guides/thinking_mode/ .
Do not assume gateway-specific medium maps identically.

| Case | Arm | HTTP | Finish | Prompt | Completion | Reasoning tokens |
|---|---|---|---|---:|---:|---:|
| a | plain | 200 | length | 1705 | 2048 | 2048 |
| b | packet | 200 | unknown, transport error | unknown | unknown | unknown |
| b | plain | unknown, transport error | unknown | unknown | unknown | unknown |
| a | packet | 200 | length | 1868 | 2048 | 2048 |

Reasoning field observed in three of four responses; no reasoning text
retained. Two reported usage records allocate all completion tokens to
reasoning, confirming 2048 is insufficient for those attempts. Native
a ended max-tokens, native b error. No accepted reviews; no accuracy
estimate. Not evidence of model incapability or effective effort
calibration beyond actual wire and observed reasoning fields.
Transport failure cause not retained; do not assume provider outage or
automatically retry ambiguous attempts. Billing endpoint also timed out
once, then responded on a separate read-only query.

Actual billing report 16:40:00Z to 16:45:00Z: both known token pairs uniquely
matched same nonempty API Key field, 2099.0534476704545 CAPS / 0.3704 RUB.
Three total same-key/model rows in window sum 0.4129 RUB; third row cannot
be uniquely bound to one of the two incomplete attempts. Exact experiment
total UNKNOWN; do not report 0.3704 as full cost or the third row as proven
attribution. No raw key fields retained. Provider usage value not cash invoice.

Next bounded experiment: same low effort, same packet and criteria, larger
output cap (e.g. 8192), explicitly a separate budget intervention.
First verify transport currentness. Do not mix with new prompt rules or
fine-tuning. No extra inference was triggered after this run.
