# Mistral Small 3.2 post-rollout rerun · 2026-12-19

This is the controlled follow-up to `research/runs/20261218-pr11-m32-postfix`.
The provider maintainer reported that the earlier watchdog fix had not reached
the streaming runtime and then reported a second fix for empty unbuffered
tool-call envelopes. This run tests the remaining factorial arms and repeats
the previously failing `SS` arm.

## Protocol

The run uses the same 71-file PR11 snapshot, DSH `0.2.2-rc.5`, NanoGPT
subscription-only routing, the original 12-request / 16384-output cap, a
180-second response-body deadline and zero transport retries. No prompt,
model profile, tool schema, source snapshot or production configuration was
changed. `SO`, `OS`, `OO` and `SS` were dispatched in fresh isolated series;
the earlier incomplete `SS` receipt was not retried or used as a billing gate.

The canonical plan is copied from the preceding probe. Private raw streams,
request IDs and credentials remain on the reviewer VM. The repository record
contains only hashes, sanitized receipts and the provider-error classification.

## Results

| Arm | Status | Seconds | Requests | Transport observation | Billing |
|---|---:|---:|---:|---|---|
| `SO` | INCOMPLETE | 68.508 | 2 | Explicit SSE `504 upstream_timeout`; HTTP envelope was 200 | Failed request receipt returned 404; cost UNKNOWN for that request |
| `OS` | COMPLETED | 28.206 | 3 | Three complete streams, final `stop` | 20,573 input / 738 output, USD 0 |
| `OO` | COMPLETED | 25.507 | 3 | Three complete streams, final `stop` | 20,416 input / 794 output, USD 0 |
| `SS` | INCOMPLETE | 9.709 | 3 | Explicit SSE `502 malformed_tool_call`; no `[DONE]` | Provider usage endpoint: 3,250 input / 116 output, USD 0 |

All four series preserved the source snapshot and correlated requested,
observed and returned tools. `OS` and `OO` have complete wire and native
receipts. `SS` has a provider-side usage record, but the strict harness marks
the stream incomplete because an error terminal is not a successful completed
stream. `SO` has no provider usage record for the failed request.

## Interpretation

The old `SS` signature did **not** recur: the prior run produced literal
`read`, 35 empty SSE deltas and a local timeout at roughly 180 seconds. The
new `SS` run returned a concrete provider error in 9.7 seconds after two valid
tool-call turns. This is evidence that the old watchdog hang was not reproduced
under the reported rollout, not proof of a universal fix.

Two residual failures remain distinct from that watchdog signature:

* `SO` ended with a provider `504 upstream_timeout` and no usage receipt.
* `SS` ended with a provider `502 invalid_response_error/malformed_tool_call`.

The experiment therefore supports a narrow conclusion: the reported rollout
changed the failure mode away from the old empty-delta watchdog in this sample,
while provider-side timeout and malformed-tool-call paths still need separate
investigation. One observation per arm is insufficient for a global reliability
claim. See `provider-errors.json` for the sanitized classification.
