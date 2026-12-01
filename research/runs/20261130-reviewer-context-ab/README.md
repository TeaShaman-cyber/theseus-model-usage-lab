# Context-volume calibration, 2026-11-30

Issue #30. Direct DeepInfra 1017, low reasoning, 2048 output cap,
fixed Boolean-seconds invariant, simple JSON, original line coordinates.
Four attempts, no retries. SQL selects prechosen lines 54–60; independent
witness on exact full functions confirms a accepts Boolean, b rejects.
This is known-invariant calibration, not blind whole-file review.

- Plan and first two attempts: fc3130b283b1f50291e1967795835633391e864f.
  Both a attempts returned HTTP 200 but the local parser raised TypeError
  before terminal usage. Their model outcome and cost are UNKNOWN.
- Local regression reproduces TypeError for explicit null tool_calls.
  Fix: 2bd467e2f76a9440978df73e8a0cfc2ca3b44949. Both remaining b
  attempts contain explicit null tool_calls and complete; 26 and 16
  nullable occurrences respectively. The exact failed a frames were
  not retained, so the cause of those specific failures is inferred.
- b full vs selected: input 1647 vs 265, output 248 vs 125, reasoning
  204 vs 81, cached input 1152 vs 0, 2.67 vs 1.206 seconds. Both
  target-specific CLEAN with correct line 59 evidence. API estimated
  cost USD 0.00012480888 vs 0.00006272; actual debits not reconciled.
- All four traces independently read back in Tempo and Langfuse.
  Langfuse EVAL completion false,false,true,true. Tool integrity on
  zero-tool requests is vacuous. Scores do not assess semantic quality.

The archived runner is the final post-fix version, with execution restricted
to remaining b cells at the fixed head; first a calls used the earlier
runner before that guard and execution_head receipt field were added.
Do not rerun paid calls from this archive. Plan, exact prompt hashes,
provider results and Langfuse readback are preserved. No raw reasoning
or private source is retained. The complete comparison remains partial;
one correct control pair cannot establish recall or precision. No
provider fallback, model judge, or new agent tool permission.

## Replay-tool maintenance

2026-12-01: simplified/hardened replay source (run_context.py) for
Sonar. Original scripts and manifest remain at 2dcfd0d6fe5190d85802012ed1c7dc5d7099f608;
recorded observations, source pins and receipt bytes are unchanged.
The current manifest identifies maintained replay scripts; source.sha256
(where present) describes the historical source, not a later working tree.
Do not rerun paid calibration from this maintenance revision.
