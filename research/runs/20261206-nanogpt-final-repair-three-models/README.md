# Bounded final-output recovery, three-model live control (#30)

Owner approved combined recovery and comparison of all three profiles.
Exact tested source: 95faf8d227dda5e881918df6f769b9278c47afc8.
CI 47583957640: mock and CRAP advisory success. 191 Python tests and
9 native DSH keyless controls passed. No historical receipt rewritten.

Offline evaluation on retained PR259 originals: DeepSeek plain JSON
accepted (4 candidates, PARTIAL), Kimi one JSON fence accepted (5,
PARTIAL), MiMo one JSON fence extracted but exact anchor still fails
(README line 14, precise trusted diagnostic). No model call or
automatic quotation rewrite in offline evaluation.

## Live protocol control, not a full-PR benchmark

Fresh public two-line arithmetic fixture, deliberately shortened source
quote requested for first answer; then one validator-directed correction.
Used the existing native DSH rc5 with each existing model profile,
subscription-only NanoGPT admission, unchanged read-only tools, scope
feedback and bounded transport retry. Eight logical requests maximum
for the tiny control, at most one correction. Sequential runs; no
paid fallback. No reopening or modifying historical native sessions.

| Model | Total seconds | Logical/physical | Correction calls | Known input | Account quota delta |
|---|---:|---:|---:|---:|---:|
| MiMo 2.6 Pro | 18.248 | 4/4 | 1 | 4221 | 4221 |
| Kimi K2.7 Code | 14.853 | 4/4 | 1 | 3662 | 7324 |
| DeepSeek V4.1 Flash 1017 | 8.730 | 3/3 | 1 | 3728 | 3728 |

All three COMPLETED, TARGET_READ, one independently confirmed arithmetic
finding; exact source quote restored, same session ID, original final
answer and prior tool result present in the correction request, native
and provider final text identities verified, source unchanged.
All physical costs reported zero, no transport retries. Remaining
subscription quota 44969932. Kimi's exact 2x discrepancy between
provider input usage and account quota delta recurred. Cause UNKNOWN;
not evidence of a monetary charge. Kimi described the arithmetic
relation rather than numeric witness; independent execution verified
add(2,3) == -1 versus 5, so both representations are correct.

Private custody: reviewer-lab, runtime
nanogpt-final-repair-three-models-20261206; systemd invocation
808e81595dab4cc6a99a0708f2e6a683, all three terminal summaries observed.
Receipt SHA256:
- MiMo 3ff122dafa55588410fb5c463da0d28592ebf2e7a7ed1286dc3c8c5118d52ce1
- Kimi c7cc7744881e01c0ec5294f1b30ae7fe735e38e51cde3a4d7f4a1b7c333cadc0
- DeepSeek 5a278b503ee197ff3eacdc6d09375839e48157dbf866e0ce053d271596c9925b

This verifies the repair protocol in actual inference, not spontaneous
format-error frequency, reviewer quality ranking or live full-PR
integration. The shared helper is exercised by the controlled live
entrypoint; frozen full-PR runners remain strict historical controls.
Next full-PR comparison must explicitly use the qualified repair
supervisor and preserve initial and corrected outputs and total cost.
No production gate change.
