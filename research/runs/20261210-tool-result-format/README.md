# Synthetic read-result presentation pilot (#49)

Frozen plan: issue #49 comment 7594067982; outcome: comment 7594113051.
DSH release source 9bf478edde5b14e6a15d3802a8834bdca83f2d97,
formatReadOutput in packages/fs/tool-fs/src/read-render.ts.
Native complete-file text envelope versus JSON with identical ordered
line numbers and record text, file path and completion information.
The original fixture generation verified lossless roundtrips. No actual
file reads or full harness execution: fixed synthetic tool-result replay.

DeepSeek 1017, automatic subscription-only NanoGPT route, requested
low effort, cap 2048. Three paired tasks, 32 records each, alternating
order. Identical request within a pair except tool-result representation.
All six HTTP200/DONE/stop, exact answers and format, no additional tools,
retries or paid fallback.

| Arm | Correct | Input | Output | Total seconds |
| --- | ---: | ---: | ---: | ---: |
| Native | 3/3 | 3938 | 58 | 6.482 |
| JSON | 3/3 | 4010 | 118 | 8.233 |

JSON adds 24 reported input tokens in each matched pair (1.83% overall).
Observed quota delta 7948; same-key billing readback matched all six
input/output counts, recorded cost 0 USD. Timing and output differences
are descriptive, not causal. These elementary tasks do not establish
global format superiority. Unknown effective upstream, one observation
per condition. Keep native renderer unchanged.

Custody: the reviewer VM GitHub integration was not attached; the
original attempt failed before creating a worktree. Only these two
synthetic, sanitized artifacts were transferred to the independently
authorized main VM via bounded text chunks. Both SHA256 identities
verified at destination, then six payload/receipt checks passed.
No credential or permission change. Raw streams were not retained:
stream hashes are observed digests, not independently replayable here.
Account balances and request IDs excluded.
