# Controlled English in historical code review · 18 December 2026

[Methods, references and reproduction](METHODS.md) · [Research #49](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/49)

The pilot did not show a consistent improvement from rewriting the task or the earlier requirement. Under the original task and raw archive Amazon Ergo filed the held-out regression, even though the archive supported the buggy implementation. That is a counterexample to any blanket claim that historical context prevents a correct review.

## Manual scoring of the primary 36 sessions

First letter = task, second = memory. O = original, S = controlled English adaptation, 0 = absent. F = filed the specific regression with a correct source anchor and reproducible behavior. U = discussed the malformed RETURN ambiguity without filing the regression. M = returned a review without identifying this regression. B = 12-request limit. T = interrupted response. Only F and U refer to the target behavior. M includes irrelevant and incorrectly formatted answers.

| Profile | O0 | S0 | OO | SO | OS | SS |
|---|---|---|---|---|---|---|
| Flash 1017 | F | F | M | M | U | U |
| Flash 1214 | F | M | M | M | M | M |
| GLM 5.4 | F | U | U | U | M | U |
| Amazon Ergo 1.0 | F | B | F | B | B | B |
| Mistral Small 4 | M | M | M | M | M | M |
| Mistral Small 3.2 | T | T | M | M | M | T |

Six target findings in 29 delivered primary reviews. No cell with rewritten memory filed the target in this sample. Of 12 such attempts nine returned reviews. The OO Ergo finding and the GLM repeat show why a single observation is insufficient. GLM previously described the ambiguity without filing on O0. This time it filed at line 72. Its report raises a contract contradiction, with the held-out fix resolving the behavior. Mistral sometimes placed descriptions of correct behavior inside findings. A schema pass does not establish a correct diagnosis.

All four capped Ergo sessions received 740 of 740 lines across the three changed files. For Mistral Small 4 only SS had complete measured line delivery. These are different failure modes. Missing a full-file read does not prove a specific line was unavailable because the patch also included text.

## Paired follow-up

Flash 1214 without memory produced O0 = F, U, M and S0 = M, F, U in chronological order within each condition. Each wording produced the same distribution in three attempts. The first apparent contrast reversed on repetition. This tiny follow-up cannot establish equivalence. There is one historical change and each other cell has one observation. The profiles are not independent samples of model lineages.

## Evidence and limits

40 sessions including four follow-ups, 245 requests, 492 correlated tools, 33 delivered reviews, 28 strict acceptances and 31 sessions with all changed lines delivered. All 243 completed provider streams matched billing. Two further body timeouts had zero-cost provider receipts only. One Mistral 3.2 SS stream returned upstream_timeout 504 inside HTTP 200. Its receipt lookup returned 404. No paid route was used. Exact aggregate usage is unknown. The 244 accounted requests total 4337108 input and 195709 output tokens, corresponding to 6611045 subscription units. No differences were observed between returned reasoning fields and their subsequent transmission where a following request existed.

Run python3 verify.py for offline checks. results.json and repeat.json contain final reviews, source delivery counts and request hashes. audit.json and repeat-audit.json contain tool correlations. transport.json and interruption.json distinguish missing finals and provider-only receipts. Keep as research. No production prompt changes.
