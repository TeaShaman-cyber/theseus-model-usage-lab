# Native qualification: PR352 original (#30)

Full exact historical Git diff and all 368 text blobs. Same read-only DSH,
NanoGPT subscription-only model, canonical reasoning mapping, low/65536
and prior deadlines. No gold or previous model answer in assignment.
Fresh independent session, no auto retry or paid fallback. Do not launch
until the PR259 qualification series is terminal. Independently
adjudicate against the archived CRAP-scope behavior witness, not Codex.

## Observed result

INCOMPLETE: 10/10 HTTP200/DONE streams, 9 delivered to native client,
one rejected downstream (ToolPolicyError), native exit 1, 60.564s.
29 tool calls executed out of 32 requested. Final response requested
three glob calls with absolute paths, including /usr, outside the
allowed repository-relative evidence interface. Existing enforcement
correctly rejected the batch; no scope relaxation or retry.
307,502 input/quota delta, 258,944 cached, 4,908 completion,
2,865 reasoning, all reported costs zero. Source roster unchanged;
19 files, 2,208 observed lines, 648/883 target lines read. All turn
hashes and canonical history up to final rejected response verified.
Grafana/Langfuse exports HTTP 200.

UNSCORED_TOOL_POLICY_FAILURE: no completed review, no target verdict.
The target report.py was read in full (78 lines); this does not establish
that the model detected or missed the known scope defect.
Failure resembles the prior native DeepInfra PR352 scope rejection,
so keep it distinct from provider stream interruption and evaluator error.
No retry or permission expansion. Proceed with independently frozen
repaired-head control, unchanged model-facing assignment and enforcement.
After the pair, consider proactive evidence-boundary clarification as a
separate controlled intervention, not a retroactive repair of this result.
