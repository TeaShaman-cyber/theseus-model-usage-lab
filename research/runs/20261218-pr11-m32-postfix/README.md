# Mistral Small 3.2 post-fix regression probe · 2026-12-18

Baseline: 6f41aabbcefc8c9ec75fd22b9f9fda8ca4219abf, research/runs/20261218-pr11-ste. Provider reported production watchdog fix after two prior 180-second hangs. Same 71-file historical PR11 snapshot, DSH 0.2.2-rc.5, subscription route, original 12-request/16384 cap, 180-second body deadline and zero retries. Original runner and relay hashes matched frozen receipt; plan differs only in order (S0/O0/SS/SO/OS/OO). Subscription inclusion and multiplier checked. No prompt, model profile, harness or production configuration change.

| Arm | Prior status / seconds | New status / seconds | New requests |
|---|---|---|---:|
| S0 | INCOMPLETE / 185.123 | COMPLETED / 35.193 | 3 |
| O0 | INCOMPLETE / 188.268 | COMPLETED / 28.615 | 4 |
| SS | INCOMPLETE / 121.284 | INCOMPLETE / 186.048 | 2 |

SS response 2: HTTP 200, literal read, 35 empty deltas, no tool call, finish, usage frame or DONE; local BODY_TIMEOUT, not a received 60-second provider timeout. Provider-only receipt: 2333 input, 55 output, USD 0. Actual upstream output and internal deadline resets not observable; no assertion that the reported deployed implementation itself is defective without provider correlation. The observed historical failure signature recurred. Remaining SO/OS/OO were not dispatched: existing billing gate halted execution (the assertion occurs before admission).

9 requests, 98 correlated tool calls, 8 matching complete-stream receipts (39237 input, 2320 output) plus one provider-only accounting record, all recorded cost zero. Total accounted input 41570 and output 2375, not a matched terminal usage aggregate. Both completed reviews failed strict schema/anchor acceptance and neither filed the target regression; S0 full 740 changed lines delivered, O0 50/740. Final reviews contain JSON fences and weak/non-defect observations. Do not equate transport completion with review quality. Different realized trajectories, small sample, no matched whole-cohort rate or global provider claim. Raw streams and request IDs excluded, kept privately on the reviewer VM for provider investigation. No further dispatch.

Offline verification: summarize.py checks exact request and response hashes, profile, tool schema and task text; audit.py checks history and tool correlation. Additional check confirmed plan equality except order, receipt states, counts and interrupted request/response hash joins. No production modification.
