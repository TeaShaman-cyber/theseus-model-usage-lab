# OpenRCA historical evidence-packet pilot

Run 46463059611, exact head d6b2ec0499dad27a58a45befd4ded308ea08bc3b.
Keyless run 46463059451 SUCCESS; both Sonar checks SUCCESS.
Public DW PR138 (open) original 0958a0429c54415173c59344ba7c8eb26d0eff52,
repair b07af6bf84789b3124d141976822b3e39ac6c729. Original comment 4733683528.
Source hash pins in packet.py; witness executes actual aggregate and
validate_curve functions on synthetic 51-row receipts, with batch constants
and digest helper stubbed. Both numeric controls pass; true and false pass
original, fail repaired. This is not a replay of the actual frozen receipts.

Four one-request arms, identical line-numbered evidence and task instruction
for direct API and native DSH. Thinking disabled, max_tokens 2048, no tools
and no retries. Native framework adds its own system context. No comment,
repair, case label or witness supplied to the model. This is a matched
evidence-first API/native-runtime comparison, not a controlled comparison
against tool retrieval on this same PR, nor a whole-PR review.

| Case | Arm | Input | Output | Outcome |
|---|---|---:|---:|---|
| a | plain | 1679 | 492 | INCOMPLETE (JSON) |
| b | packet | 1853 | 435 | INCOMPLETE (anchor) |
| b | plain | 1691 | 441 | BUG, three other claims |
| a | packet | 1843 | 482 | BUG, target missed, three other claims |

All four HTTP200, stop. Both native sessions completed, no tool events.
No accepted finding identifies Boolean seconds acceptance; do not score
invalid outputs as clean or assert their unretained content lacked the target.
On original, accepted native finding at line 48 asserts Python dict equality
distinguishes scalar types: contradicted by executing
{"hit":1,"all":True} == {"hit":1.0,"all":1}. Its claim that current malformed
eligible escapes validation contradicts the strict type assertion in
validate_curve, which is called on each arm. Baseline validity is separate
and was not established by this experiment. Duplicate path claim says either
digest accepted, whereas dict construction keeps the last; baseline
malformation scenario requires separate requirements and adjudication.
On repaired, shared metric-arm denominator and fixed row-ID universe are
consistent with the frozen-replay verifier's stated scope, not established
defects. Extra span-count keys may be ignored; requirement for a closed
key set is not established. Do not equate any BUG verdict with a true
positive or assume corrected version is universally bug-free.

Provider report 16:32:00Z–16:34:30Z: four unique input/output token-pair
matches, same nonempty API key field. Plain 746.97988602272733 CAPS,
0.1318 RUB; packet 774.53673340909094 CAPS, 0.1367 RUB; zero cached tokens.
Total 0.2685 RUB provider usage value. No raw key fields retained.
Run failed because two output contracts rejected. Do not merge as a
successful reviewer. Next experiment should separate reasoning configuration
from architecture: a matched reasoning-enabled baseline, target-specific
ground truth, and independent finding validation. No training or new
infrastructure was started.
