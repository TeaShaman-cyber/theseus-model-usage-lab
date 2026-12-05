# Native tool boundary controls (#30)

Follow-up to incomplete PR352 review. Frozen probe 2fb32be, run in
reviewer-lab with published DSH 0.2.2-rc.5, Node 24.20.0 path and the
unchanged repository relay/profile from 900b52a. The source fixture
contains one harmless Python file; the excluded fixture is an empty
private sibling directory. No real external path was requested or
accessed. All provider responses are scripted, loopback-only.
No external inference or telemetry export.

Both controls first read the same allowed source file successfully.
The missing arm requests a nonexistent file inside the snapshot:
the correlated native tool result reaches the next model-facing
request, a scripted final is delivered and native exit is zero.
The excluded arm proposes a glob outside the snapshot: the unchanged
relay rejects it before native execution, records ToolPolicyError and
FAILED downstream delivery, and native exit is nonzero. No additional
provider request or final receipt follows. All five response streams
complete at the scripted provider; digests and source integrity checked.
Results are summarized in result.json, not full raw trace retention.

This reproduces the relevant distinction in #352: an ordinary missing
file is a recoverable tool result, while a repository-scope violation
is a fail-closed supervisor stop. It does not show that the real model
can recover from a denial or that the native read-only preset alone
enforces repository-only reads. Installed DSH sandbox documentation
explicitly describes read-only primarily as a write-effect policy.
The additional relay boundary remains required and unchanged.

Research implication: preserve scope rejection and the failed-session
denominator. Explicitly describe unavailable external evidence as
unresolved before tool selection in future independently frozen tasks;
measure actual model adherence rather than infer it from these
scripted controls. No permission expansion, resumption of denied
actions, transport policy change, new runtime layer or production QA
integration. No repeat of PR352.
