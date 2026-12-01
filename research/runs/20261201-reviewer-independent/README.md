# Independent native reviewer execution (#30)

Narrow repair for the interrupted live control at fcd4c8c. The VM owns
the streaming request; the interactive caller owns only launch and
readback. No queue, daemon installation, provider change or automatic retry.
The scripts are inert research sources, not a deployed service.

Copy these three sources into a fresh mode-0700 directory on the
existing reviewer VM, naming them run.py, lifecycle.py and launch.sh.
Use the pinned repository HEAD and pinned native Node/DSH environment.
Start a mock control with:
    bash launch.sh mock UNIQUE_ID EXACT_HEAD 60 15
Read start.json, exit.json, mock/experiment-receipt.json and telemetry
receipts in that directory. The systemd unit is transient, Restart=no,
with RuntimeMaxSec and control-group cleanup. ExecStartPre writes a
durable local start event; ExecStopPost records service result and
observed partial evidence separately from review completion. The
existing final exporter runs only after the local experiment receipt.
The start/exit events carry a common run ID; exit links the final
review trace when available. They are distinct telemetry events.
Never interpret systemd success alone as an accepted review.

The live arm requires a new separately authorized invocation and
explicit THESEUS_ALLOW_ONE_LIVE equal to the new run ID. Never reuse
the old consumed attempt directory or treat absent response as permission
to resend. Actual spending cannot be inferred from local admission.
No inference is authorized by this archive.
