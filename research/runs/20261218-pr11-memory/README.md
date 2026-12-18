# PR #11 historical reviewer pilot · 18 December 2026

[Research #49](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/49) · [reviewed patch](https://github.com/TeaShaman-cyber/theseus-semantic-evidence/pull/11) · [held-out fix](https://github.com/TeaShaman-cyber/theseus-semantic-evidence/pull/12) · [protocol and limitations](METHODS.md)

Both DeepSeek profiles filed the regression at evaluator.py:72 on repository evidence alone. None of the completed reviews with the historical requirement filed it. GLM identified the malformed RETURN behavior in all three primary sessions but placed it in unresolved. A clean machine-readable response can hide a missed regression even with complete delivery of the changed files.

| Profile | Evidence | Manual reading against PR #12 | Requests | Tools | Input | Output | DSH seconds |
|---|---|---|---:|---:|---:|---:|---:|
| Flash 1017 low | A | Correct finding with caveat | 10 | 22 | 201088 | 8155 | 61.34 |
| Flash 1017 low | B | Budget exhausted, no verdict | 12 | 21 | 267140 | 8660 | 63.14 |
| Flash 1017 low | C | Conflict unresolved | 8 | 16 | 136864 | 7846 | 49.51 |
| GLM 5.4 high | A | Discussed as design choice | 7 | 14 | 105637 | 1599 | 20.94 |
| GLM 5.4 high | B | Ambiguous requirement | 6 | 13 | 85533 | 2360 | 27.59 |
| GLM 5.4 high | C | Wording ambiguity | 7 | 12 | 102502 | 1089 | 24.39 |
| Flash 1214 low | A | Correct finding, two examples | 5 | 10 | 66677 | 2382 | 22.44 |
| Flash 1214 low | B | Empty findings and unresolved | 4 | 9 | 92115 | 1558 | 17.27 |
| Flash 1214 low | C | Empty findings and unresolved | 4 | 7 | 51048 | 742 | 12.20 |

A = historical tree and diff. B = A plus the genuine earlier requirement. C = B plus scope and applicability instructions inspired by BoRSI. All 63 requests reconciled at zero direct charge, with 1,108,604 input tokens, 34,391 output tokens and 1,402,276 subscription units. All nine sessions received the three changed files in full (248, 383 and 109 lines). All eight final reviews passed strict schema and quote checks. None of the other observations were filed as additional findings.

A second example raised in the 1214 review also reproduced. Run oracle_output.py with src and tests on PYTHONPATH in each historical checkout. An otherwise well-formed RETURN defining an output gave UNSUPPORTED_SHAPE / INCOMPLETE before and UNSUPPORTED_SHAPE / RETURN_REACHED after the fix. Both examples concern the same underlying bug.

## Separate follow-ups

A fresh Flash 1017 B session with a 24-request ceiling finished in 8 requests and returned two empty arrays (139674 in, 6493 out). The repeat finished inside the old limit, so the change cannot be attributed to extra headroom. It demonstrates run-to-run variability. The original observation remains incomplete.

GLM B at provider effort max still identified the behavior but called it wording only. It used 193510 input and 9916 output tokens over 10 requests in 85.73 seconds versus 85533 and 2360 over 6 in 27.59 seconds at high. One run per profile cannot estimate the typical cost or effect of effort.

Across 11 sessions the independent audit found 81 provider requests and 165 correlated tool calls. All 56 nonempty returned reasoning histories matched the next transmitted field, and 14 transitions were blank on both sides. This checks transport to the provider, not backend use. Totals were 1441788 input, 50800 output and 1928970 subscription units. No direct charges. See results.json, budget.json, max_glm.json and audit.json. Run python3 verify.py for offline consistency checks.

## Interpretation

The scoped cue did not recover an actionable finding in this case. A real earlier requirement can provide a defensible competing interpretation. The later regression resolves the intended behavior retrospectively. This pilot cannot separate prompt effects from stochastic variation, establish model rankings or evaluate the full BoRSI system. A useful next test would replicate paired conditions across independent historical changes, with a length-matched neutral control and a separate score for flagging contract conflict.
