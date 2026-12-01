# Repository-review follow-up: spend and continuity (#30)

The real first session stopped after 12 successful provider calls because
the supervisor's chosen call-count guard rejected call 13 locally.
Provider estimates totaled USD 0.00903015512. No final review. Replace
that quota with an explicit estimated-USD admission threshold, preserving
the same read-only tool access and per-response profile. This is NOT a
hard billing cap: the admitted next call can cross the threshold, and
missing or incomplete cost evidence prevents further admission.
The amount is required at launch (sixth argument, e.g. 0.01 for mock);
no new paid session is authorized here.

The supervisor now retains native session state and the public snapshot
at a stable owner-controlled path recorded in workspace.json. On normal
exit it seals the workspace mode 0700. Retain until review reconciliation
or explicit cleanup; do not delete incomplete sessions. The existing
keyless native control proves continuation after a local spend stop
within the same relay process and session ID, retaining evidence and
prior reasoning. Independent cross-process resume from retained state
is not yet verified; never auto-relaunch a consumed attempt.
