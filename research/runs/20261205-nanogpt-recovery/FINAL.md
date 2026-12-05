# NanoGPT incomplete-slot recovery — completed 2026-12-05

All 14 originally incomplete slots reattempted once on identical source-only
prompts, model IDs and sampling. 26 originally completed slots untouched.
New limits: 1800s body, 1920s total/socket, 1950s service; up to 65536
completion tokens (HY4 64000; Nex 32768). No paid fallback or new provider.
Original failures retained rather than replaced in the evidence record.

| Slot | Original outcome | Recovery | Seconds | Total tokens |
|---|---|---|---:|---:|
| Amazon Ergo pagination A | timeout | full target, strict JSON | 46.060 | 7881 |
| Kimi pagination A | timeout | full target, strict JSON | 131.087 | 9393 |
| Kimi pagination B | timeout | clean, strict JSON | 348.598 | 18126 |
| DeepSeek Pro pagination B | timeout | strict JSON, additional documentation observation | 350.689 | 24970 |
| DeepSeek Flash CRAP A | timeout | localized target, strict JSON | 132.240 | 15719 |
| DeepSeek Flash CRAP B | timeout | clean, strict JSON | 539.956 | 44221 |
| MiniMax CRAP B | timeout | strict JSON, refuted and unsupported findings | 350.468 | 27615 |
| HY4 CRAP B | timeout | strict JSON, refuted and unsupported findings | 248.372 | 23633 |
| HY4 CRAP A | timeout | completed stream, malformed JSON | 199.694 | 20216 |
| MiMo CRAP A | output limit | completed stream, missing required qa_known | 195.671 | 29046 |
| LongCat A/B | 503 twice | 503 twice, service_unavailable | — | — |
| Nex A/B | 503 twice | 503 twice, service_unavailable/all_fallbacks_failed | — | — |

All ten originally locally interrupted slots completed generation; eight
strict-schema completions. No body timeout or length stop in recovery.
Five completed requests exceeded the old 240s body-time allowance
(wall durations 248–540s; original successful headers within seconds).
Best available original-slot coverage: 36/40 finished generation, 34/40
strict reviews, two schema failures, four repeated provider 503s.
These are 54 total attempts, not 54 independent test cases. The new
deadlines and token limits differ from the original conditions; sampling
variability also matters. Do not rank using mixed conditions without
qualification.

Kimi and Amazon Ergo now have complete clean pagination pairs. DeepSeek
Flash has a localized CRAP defect and a clean control. MiniMax and HY4
control claims about absolute LCOV paths conflict with retained native
CI artifacts (57 matched measured Python files, zero unknown units).
TypeScript metadata observation is unsupported as a functional defect.
DeepSeek Pro's documentation observation is technically relevant to the
individual git command; the canonical historical gate checks both unstaged
and staged changes. MiMo's source mechanism and shard_bundle.py example
are meaningful but schema fails; its 23-file count is inconsistent with
22 measured tracked script files, and verify_repo.py has no functions.
HY4 A malformed JSON is not scored as a completed review.

220820 reported tokens, USD 0 for ten usage-bearing responses; four
503s have unknown usage/cost. Weekly subscription quota 59817727 ->
59770129, delta 47598 at account level, not per-request attribution.
Subscription-only billing, balance spending and overage disabled verified
before and after. No production config changes.

All 14 request identities, terminal receipts and exact complete streams
independently checked after two SHA256-verified transfers. 46 existing
transport/lifecycle tests and 3 error projection tests passed. Error
receipts retain safe code/type and byte-count/digest, not arbitrary
provider error text. Complete records and adjudication in report.json.
