# Snapshot-isolated GLM PR259 rerun (#30)

This is a new controlled run, not an edit to the historical GLM runner or its receipts.

It reuses the exact base plan and assignment from
research/runs/20261206-nanogpt-dsh-glm-pr259-repaired after checking their
SHA-256 values. The model, NanoGPT subscription route, GLM model ID, reasoning
profile, review prompt, source manifest, tool scope, retry limits, deadlines and
final-output correction policy are unchanged.

The sole intended intervention is source-snapshot isolation:

1. Materialize the exact 301-file source manifest.
2. Verify file roster, byte lengths and SHA-256, then seal the model-visible
   source tree read-only (files 0444, directories 0555).
3. Give independent QA a separate writable copy containing only the
   manifest-listed files. The model cannot access that sibling directory.
4. Set PYTHONDONTWRITEBYTECODE=1 and an external PYTHONPYCACHEPREFIX
   for child Python processes.
5. Exercise the exact session_search.search import twice: once against the
   read-only model snapshot with bytecode writing otherwise enabled, and once
   against the writable QA copy with bytecode disabled. Both must import
   successfully and leave zero .pyc files in their respective trees.
6. Use the exact-manifest reader for all source-integrity checks. A mismatch
   is a typed INCOMPLETE result and is written to the receipt; it must not
   escape finalization and destroy the receipt.

The QA copy is retained beside the model snapshot under the private run
workspace. It is not added to model tool scope and does not replace the
source manifest as evidence authority.

Run python3 -B run.py --preflight before inference. This command uses only
local Git objects and temporary directories; it makes no model request.
The live run remains subscription-only and stops if the current NanoGPT
subscription policy, quota or included-model check fails. No paid fallback.

Before starting the transient systemd service, run
python3 -B run.py --prepare-runtime once. This creates only the private runtime
directory and verified source.git symlink so the systemd ExecStartPre lifecycle
receipt can be written before the main runner starts. The main runner accepts
that exact prepared state and refuses reuse after a live directory exists.

Historical runs, plans and receipts remain immutable. The new run records
both the historical base-plan hash and its own snapshot-isolation plan hash.


Execution uses the same bounded transient systemd pattern as the preceding
GLM/MiMo runs: RuntimeMaxSec 2h5min, TimeoutStopSec 40s, KillMode control-group,
Node 24.20.0 in PATH, and lifecycle start/exit receipts. The lifecycle wrapper
reuses the established recorder but points it at this run's own runtime folder.


## Completed matched rerun

The snapshot-isolated live run completed successfully. See independent-qa.md
for the model review, independent test results, direct reproduction of all
three findings, trace metrics and remaining uncertainty.

The Tempo trace contains 11 model generations, 26 correlated tool spans and
11 context.request_projection spans. All projections were append_only; no
suffix was removed and no compaction/rehydration was exercised. The final
request contained 40 messages (186,559 canonical bytes; 189,708 wire bytes).
Across requests, input was 342,044 tokens, of which 295,424 were cache reads.
This is a short-session prefix-cache baseline, not a compression result.
