# Sequential HTTP transfer recovery (#30)

Execution head 87aa3fac62fc9138d2d49a9eace8bf4b6e578796. Reused the
frozen http-a-old arm and exact protocol after tiny DeepInfra nonstream
control succeeded. One paid call, no automatic retry. Provider HTTP200,
complete SSE, finish stop, 6902 input / 47882 output, including 47464
reasoning and 418 other tokens, 330.712s, estimated $0.014753704.
Downstream delivery failed with BrokenPipeError. Native error exit1;
no accepted review, no recoverable final content in receipt. Remaining
three arms not invoked. Do not equate complete upstream stream with
completed native review. No conclusion on reviewer quality.

Installed DSH rc.5 pi-ai config.ts default streamIdleTimeoutMs=300000;
adapter.ts idleWatchdog guards the stream and emits TIMEOUT. Our historical
adapter buffers entire response, permits up to 600s. Likely timeout
mismatch; exact native error text of paid attempt was not persisted.
Scaled independent native keyless replay: delay 800ms, idle 100ms ->
TIMEOUT, exit1 and server BrokenPipeError; same response idle2000ms ->
completed exit0. Both exactly one scripted request, no API usage.
Align native profile with 620000ms, retaining 600s provider stream and
650s process limits for long experiment, no extension to provider output
cap or permission. Shorter existing process bounds remain unchanged.
Unit regression first failed with absent config, then passes after change.
The real paid long-duration fix is not yet verified.

Grafana readback: error root, model transport_error, 47464 reasoning,
328.884s model span. Langfuse exact usage, completion integrity false,
no-tool integrity true. Cost estimate not individual billing ledger.
No raw reasoning or private history archived. run.py.txt is exact inert
experimental adapter, not an automatic entrypoint.
