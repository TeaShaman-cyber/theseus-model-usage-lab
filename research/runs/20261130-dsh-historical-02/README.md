# Historical calibration rerun (not whole-PR parity)

Run 46458095348, tested head f274eaaf67564940899fbf94f5f4b70702ceb4d0.
Run conclusion failure because two controls did not complete. Keyless
46458095129 success; Sonar checks success. The earlier guard implementation
passed ten tests and independently read-back mock artifacts.

| case | arm | calls | input | output | result |
|---|---|---:|---:|---:|---|
| a | plain | 1 | 752 | 206 | completed; target defect found |
| b | harness | 1 | 1107 | 79 | incomplete, relay rejection |
| b | plain | 1 | 773 | 455 | incomplete, validator ValueError |
| a | harness | 2 | 3124 | 624 | completed; both reads and target defect found |

All five requests returned HTTP 200 from BotHub, thinking disabled, no
retries. On a, the native harness returned two correlated real read
results and terminal completed. Additional findings about push/fork bases
are not independently confirmed; the task wording does not uniquely
specify event-specific base semantics. Do not count extra findings as
confirmed defects. The b control has no accepted verdict in either arm;
its provider response ended normally in the plain arm, but its final
content did not pass the validator. Exact rejection reason was not
retained. Do not score incomplete as CLEAN or BUG.

Actual provider XLSX report on exe.dev: UTC 16:07:00–16:09:00,
all five unique prompt/completion pairs matched the model and the same
nonempty report API Key field. No key field values or account information
retained. Plain: 359.32866846136365 CAPS, 0.0635 RUB, 768 cached tokens.
Harness: 635.22530020227279 CAPS, 0.1121 RUB, 1024 cached tokens.
Total 994.55396866363644 CAPS, 0.1756 RUB. Report RUB is provider-reported
usage value, not necessarily a cash invoice. Five calls consumed 5756
input and 1364 output tokens. This is a bounded diagnostic repeat of
the same two cases, not a held-out test or evidence of population accuracy.
No training runs. Preserve both failed controls and the successful positive.
