# NanoGPT subscription candidate screen — completed 2026-12-05

28 distinct frozen requests, 14 profiles, one historical A/B pagination pair.
20 complete HTTP 200 / DONE / stop / strict JSON; eight incomplete (four
HTTP 503 and four HTTP 200 body deadline failures). No retry, paygo fallback
or production reviewer change. All plans and terminal evidence retained,
including incomplete response captures where present. Exact source-only
prompts reused from the prior experiment. Full live subscription catalog
and selection reasons are in catalog.json and candidates.json.

| Model | A: original defect | B: corrected version | Pair tokens | Sum request seconds |
|---|---|---|---:|---:|
| MiMo V2.6 Pro | full | clean | 16954 | 83.304 |
| StepFun 3.7 Flash Thinking | full | clean | 21253 | 157.980 |
| Tencent HY4 Preview | full | clean | 42769 | 419.556 |
| GLM 5.4 Thinking | full | additional actor-attribution observation | 11920 | 134.757 |
| MiniMax M4 | full + actor-attribution observation | actor-attribution observation | 25944 | 283.557 |
| DeepSeek V4.1 Flash Thinking | full | actor-attribution observation | 52837 | 432.334 |
| DeepSeek V4 Pro Thinking | full | body deadline | unknown | 371.514 |
| Nemotron 3 Ultra | missed | clean | 7423 | 4.776 |
| Qwen3 Coder | missed | clean | 6923 | 2.617 |
| Devstral 2 | missed + unsupported finding | clean | 7399 | 3.793 |
| Amazon Ergo | body deadline | clean | unknown | 344.558 |
| Kimi K2.7 Code | body deadline | body deadline | unknown | 486.909 |
| LongCat 2.5 Preview | HTTP 503 | HTTP 503 | unknown | 0.274 |
| Nex N2.5 Pro | HTTP 503 | HTTP 503 | unknown | 0.426 |

7/10 full original-target detections among completed A requests; 7/10 clean
completed B responses. Three strict clean A/B pairs. Three additional pairs
found the target and a distinct actor-attribution concern, not a recurrence
of the pagination bug. On exact historical A and B classifier sources, local
synthetic replay confirmed the prefix-only actor check: authentic FINDINGS
became CLEAN with a later synthetic lookalike actor; ordinary unrelated actor
did not change FINDINGS. Account existence and posting permission not tested.
This is a conditional attribution defect, not evidence of live exploitation
or a claim about current source. No external comment or account created.

MiMo A overgeneralized the condition to any PR above 100 comments, while its
concrete evidence establishes the conditional later-page omission. Devstral
A's malformed-input validation finding is unsupported under the valid-input
contract. No unsupported additional findings on the other completed requests,
no erroneous QA-known attribution. The preregistered strict clean-pair metric
does not count the B actor-attribution observations as clean; those
observations are evaluated separately, not called false positives.

219346 provider-reported total tokens across complete calls; reported cost
USD 0 for all 20. No cost field for incomplete attempts. Account weekly
remaining quota 59971180 -> 59865161 (difference 106019); account-level
measurement, not exact per-request attribution. Subscription-only policy
and no paid fallback remained confirmed; actual cash-balance change not
independently measured.

Next shortlist: GLM, MiMo, StepFun, MiniMax, DeepSeek Flash and HY4
for a second existing independent historical A/B family. GLM has lowest
completed total token count among the six target-detecting complete pairs
and an additional reproduced observation; MiMo is fastest among the strict
clean pairs. This is a screening result, not a universal model ranking.
DeepSeek Pro remains an interesting partial result; Kimi and other incomplete
profiles have unknown review quality, not a measured miss. No production
selection or architecture change. 32K cap, default reasoning profiles,
six concurrent slots and inherited 240s body deadline are experiment
conditions; transport failure and model capability must remain distinct.

Offline pre-admission QA: 40 harness + 6 lifecycle tests passed; all 28
frozen source prompts and hashes verified before inference. All terminal
records independently replayed on the primary VM after SHA-256 verified
transfer from reviewer VM. Results and provenance in report.json,
checkpoint.json and actor-attribution-replay.json.
