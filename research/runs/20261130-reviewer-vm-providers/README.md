# Interactive provider comparison on reviewer VM (#30)

2026-11-30; checkout 2bbab49d86d8b48391602c6983c6ee1b970935d7.
Same public pinned OpenRCA source and witness as previous pilot. Direct
HTTP SSE, no DSH in this comparison. Provider-held proxy injection;
no credentials in these files. All calls one attempt, no retries.
Three concurrent requests per first two batches; latency is a
single concurrent observation, not a provider benchmark. Model IDs
are nominally the same; weights/serving parameters not independently
verified. Provider-specific documented reasoning controls: BotHub
thinking enabled + reasoning_effort low; DeepInfra reasoning_effort low;
OpenRouter reasoning.effort low, only exact endpoint slug, no fallbacks,
require_parameters true. Docs:
https://deepinfra.com/blog/deepseek-v4-1-flash-model-overview-integration
https://openrouter.ai/docs/guides/routing/provider-selection

Tiny JSON arithmetic: 3/3 correct, reasoning tokens 21/35/28
(DeepInfra/direct, OpenRouter pinned DeepInfra FP8, BotHub).
Identical full OpenRCA a packet: all three HTTP200 length, 8192 reasoning
tokens and zero final characters. OpenRouter reports DeepInfra. BotHub
reports Bothub, ultimate backend unknown. Thus BotHub and DSH are not
necessary for reproduction. Fireworks via OpenRouter pinned endpoint
also returned reasoning but timed out; no final usage, not proven
budget exhaustion. Shortening source to lines 54–60 of each case,
retaining general review/output contract and lowering cap to 2048,
still exhausted both calls (all reasoning). Not a length-only ablation.

Targeted diagnostic: same excerpts, same cap, same DeepInfra low,
but replace general task/strict anchor output with a single invariant
and verdict/evidence JSON. Both completed: a BUG for Boolean accepted
(297 reasoning tokens), b BUG for large finite int causing OverflowError
(537 reasoning tokens). a identifies original target. b does not claim
Boolean acceptance; separate overflow observation is independently
reproduced on BOTH original and repaired aggregate bodies using 10**400.
The proposed broad finite-JSON-number contract was supplied by this
experiment, not a newly established historical requirement. Therefore
overflow is a confirmed behavior and candidate defect, NOT yet an
accepted historical bug. Both numeric controls pass, Boolean fixed.
This is a guided diagnostic, not blind whole-PR recall or a clean/bug
binary score. The prompt and output schema changed together, so their
individual effects remain unknown. No causal claim from one sample.

11 requests, 10 with usage, one Fireworks timeout unknown. API-reported
cost/estimated_cost retained per row; not reconciled against account
billing. Do not equate reported estimates with actual debits.

Artifacts and three exact diagnostic scripts transferred as JSON text
via authorized VM tools, SHA-256 verified on both ends. To reproduce
manually on the reviewer VM, copy the three scripts into the ignored
research/deepseek-harness/ci-smoke-receipt directory at the exact
checkout. Scripts issue paid requests when executed; no CI trigger.
Run provider_compare.py tiny deepinfra openrouter bothub, then
provider_compare.py a deepinfra openrouter bothub, then
provider_followup.py, then provider_targeted.py.
No automated review authority. 18 existing offline tests passed.
Next: separate prompt-scope from schema ablation, then test multiple
invariants on independent held-out historical pairs, with evidence
validation and explicit coverage. Do not count target-guided prompts
as blind discovery.
