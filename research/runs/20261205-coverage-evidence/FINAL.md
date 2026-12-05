# Completed native coverage/report evidence transfer (#34)

Eight fresh requests completed on existing NIM Nemotron profiles; HTTP 200,
DONE, stop, strict JSON in all eight. No retries or paid fallback.

| Model | Localized target base / evidence | Full target base / evidence | Strict usable base / evidence | Unsupported findings base / evidence | Total tokens base / evidence |
|---|---:|---:|---:|---:|---:|
| Super | 1/1 / 1/1 | 0/1 / 1/1 | 1/2 / 2/2 | 1 / 0 | 35417 / 35061 |
| Lightning | 0/1 / 0/1 | 0/1 / 0/1 | 1/2 / 1/2 | 0 / 0 | 22153 / 24818 |

Super baseline correctly explained the omitted directory mechanism; it did
not identify an individual concrete witness or measured artifact discrepancy
under the frozen full-target criterion. It also claimed the TypeScript parser
and label were wrong for JS; functional failure is unsupported (pinned native
JS calibration succeeds, actual reports contain 81 JS units). Evidence arm
gave the measured 22 LCOV files / zero report units, exact source selection
mechanism and no extra finding. Lightning missed the target in both arms.
All four corrected controls had no findings; no incorrect QA attribution.
Zero unknown rows in a report is not evidence that every required unit is
present. No broad claim of corrected implementation perfection.

Localized targets 1/2 -> 1/2; strict full targets 0/2 -> 1/2; usable
2/4 -> 3/4. Total reported tokens 57570 -> 59879 (+4.0%); Super -1.0%,
Lightning +12.0%. Super defective-case request alone 20614 -> 14083 (-31.7%);
See exact per-slot usage in checkpoint.json. No causal
population or billing inference. Baseline variability matters: in prior
CRAP instruction experiment Super missed, Lightning found the target;
fresh baseline reverses that result with identical wire hashes.

Native artifact identities independently verified: archive API digests,
actual merge checkout parent and relevant source diff, report source SHA,
per-root projection and exact member hashes. Python LCOV byte-identical.
440 existing Python function rows exactly equal, 86 additional script units
from 20 files, four of those above 30; the three covered Python files with
no corrected report units contain no FunctionDef/AsyncFunctionDef nodes.
Four extraction and 46 existing transport/lifecycle tests passed. Real
native artifact members retained, no unrelated test logs. Eight exact
response streams (8953345 decoded, 270369 gzip bytes) and full request,
terminal, hashes and score receipts retained.

Transfer to second selected family shows improved evidence quality for
Super, not increased localization; Lightning does not reliably convert
even conspicuous measurements into findings. This motivates a separate
experiment using deterministic relation witnesses/explicit scope obligations
and testing the model's interpretation, rather than assuming a table of
facts suffices. Not production promotion; one observation/cell, two selected
historical families within one repo, no held-out autonomous search benchmark.
No new storage or production reviewer change; NIM billing unknown.
