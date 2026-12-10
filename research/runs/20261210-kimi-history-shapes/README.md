# Synthetic Kimi input-history representation probe (#49)

Frozen plan comments: #49 comment 7593855680 and follow-up 7593918667.
Existing NanoGPT subscription-only route; Kimi K2.7 Code; six serial
requests, 1024 output cap each, historical requested high effort. No
actual tool execution. All history is authored synthetic catalogue data,
not previously generated private model reasoning. Automatic upstream
identity and effective effort remain unknown.

Cross-turn: canonical and structured historical notes both returned
UNKNOWN (162 input tokens each); the negative control returned UNKNOWN
(162). Same-turn: both historical-note arms returned UNKNOWN (158 input
tokens each); visible user-context positive control returned the correct
label (169). All six HTTP200/DONE/stop. Reported cost zero; total quota
delta 1942. Same-key request billing readback matched all six input and
output values; reasoning counts were null. Request hashes independently
checked against retained local plans and result receipts.

This is failure to demonstrate semantic use of an authored historical
note on either representation in these two fixtures. Equal token counts
are not proof of identical rendered prompts. The positive control shows
the task is solvable with ordinary visible context, not that any provider
specification was violated. One observation per condition, different
fixture boundaries, unknown upstream identity; do not infer general
equivalence, or attribute the result to stripping, model behavior, or
an individual adapter. Do not change the qualified history-preservation
mapping on this evidence alone.

plan.json records exact synthetic payload objects; reconstruct request
bytes with Python json.dumps(ensure_ascii=False,separators=(',',':'))
in retained key order. results.json records safe receipts and billing
readback, not raw generated text or complete SSE. Stream hashes are
observed digests, not independently replayable here: raw streams were
not retained for this probe. Private account quota balances and request
IDs are excluded. No production change or new paid route.
