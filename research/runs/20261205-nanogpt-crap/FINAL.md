# NanoGPT six-profile second-family screen — completed 2026-12-05

Same six competitive profiles from first screen, same wire settings and
original source-only CRAP A/B packets as prior NIM experiments. 12 distinct
requests, 6 complete HTTP 200 / DONE / stop / strict JSON, 5 body deadlines
and 1 DONE/length termination. No retries, no paid fallback, no production
change. Reused existing transport and independent replay.

| Profile | A original | B corrected | Reported pair tokens | Sum request seconds |
|---|---|---|---:|---:|
| GLM 5.4 Thinking | missed | clean | 18288 | 308.894 |
| MiMo V2.6 Pro | output limit | clean | 50481 | 316.168 |
| StepFun 3.7 Flash Thinking | missed + refuted claim | unsupported finding | 32634 | 246.553 |
| MiniMax M4 | localized + unsupported finding | body deadline | unknown | 422.001 |
| DeepSeek V4.1 Flash Thinking | body deadline | body deadline | unknown | 482.267 |
| Tencent HY4 Preview | body deadline | body deadline | unknown | 483.793 |

Only MiniMax localized the omitted scripts directory on the original case,
using the supplied path inventory generically rather than an individual
valid witness or measured discrepancy. Thus 1/3 localization, 0/3 full
targets among completed A, 2/3 clean B. Five body deadlines are not semantic
misses. MiMo hit the explicit 32768 completion-token cap; its usage was
reported (35901 total, USD 0), but no complete final review. All six
completed answers passed strict schema; no QA attribution error.

Adjudication: actual original native CI artifact (run 46165172370, retained
in 20261205-coverage-evidence) contains Python LCOV and CRAP report, directly
refuting StepFun A's claim that combine prevents report generation. Exact
original run.sh sets COVERAGE_FILE=$OUT/.coverage before coverage combine.
Corrected tree c00199a905a3e922c04a8190e43ba576921beeb3 contains 14 top-level
functions/tests/*.test.mjs and zero nested .test.mjs files: StepFun B's
hypothetical missing nested tests not established on this tree. MiniMax's
additional TypeScript label concern describes actual metadata but establishes
no behavioral failure or documented downstream contract violation; retain
as unsupported functional finding, not claim that metadata is ideal.
Prior native calibration passed and both reports contained 81 JS units.
Ground truth: identical coverage, 86 additional script units, 20 files
with functions, not a model answer. Do not silently relax frozen criteria.

81217 total reported tokens across six completed responses; 117118 including
MiMo's truncated response. USD 0 reported for seven usage-bearing requests;
five other attempts lack cost/usage. Account quota delta 47434 (59865161 to
59817727), account-level only. Subscription-only policy, no balance spending,
no overage verified before and after. The 240s body deadline, 32K output cap
and six-slot concurrency are trial conditions, not inherent model latency
or ability limits. Quality on incomplete cases unknown.

No model yet produced a full clean CRAP pair. GLM and StepFun completed both
pairs but did not find the second target; MiMo's initial strong result
did not transfer conclusively because of the length stop. Do not buy a
new subscription, select a production model, or add context machinery based
on this result. Distinguish reliable completion and engineering judgment.
A sensible next bounded test is a small, predeclared reasoning-effort and
latency calibration on the same plain prompts (no automatic retry of this
frozen trial); choose concrete supported provider parameters rather than
assuming model names guarantee quality. One observation per condition,
selected historical families in one repository.

Exact 12 source prompts verified before admission; existing 46 transport
and lifecycle tests passed in first screen, unchanged transport reused.
All 12 terminal records and capture hashes verified; complete response
streams independently replayed after SHA256-verified 346968-byte transfer
from reviewer VM to primary Git worktree. No external storage, keys or
services introduced. See report.json for exact per-slot adjudication.
