# Private interactive wire debugging (#30)

Owner explicitly requests full observable model exchange on the dedicated
reviewer exe.dev VM during research. This is separate from the existing
final-response custody and public/CI metadata-only telemetry. Opt-in via
WireDebug, attached to the same single-request no-tool packet relay.
No extra service or credential access. Private records may contain prompt,
source, reasoning returned by the provider, final content and diagnostics.
Do not publish them to Git, CI artifacts, Grafana or Langfuse. No auth headers
are recorded; only allowlisted response headers. This observes API-visible
reasoning, not internal model state or encrypted network traffic.

Files: native-request.json and provider-request.json (exact bytes before
send); provider-response-meta.json (HTTP status and allowlisted headers);
provider-response.sse (raw bytes actually read, including reasoning, partial
and malformed streams, or bounded HTTP error body); wire-timing.jsonl (byte
offsets, local wall/monotonic arrival time); wire-terminal.json (length,
hash, truncation, finish/usage/delivery). Native stdout/stderr and exit are
saved when native subprocess returns. On hard process timeout only already
written relay records are guaranteed. Decoder stops at [DONE]; does not
claim unconsumed trailing bytes or provider internal trace. Raw response
recorded before validation, fsync roughly once per second and on finish.
Missing terminal means interrupted, not complete. Existing files are never
overwritten. File mode 0600, directory 0700 owned by supervisor.

Per attempt bounds: two requests <=64KiB each; SSE <=32MiB, error body
<=64KiB, timing <=16MiB, native stdout/stderr <=8MiB each. Timing truncation
is independent of response truncation. Full final journal remains <=1MiB.
Capture failure is explicit; failure before provider dispatch prevents paid
request, subsequent write failure can interrupt generation. No indefinite
retention or VM-loss guarantee: preserve these private records until owner
review and explicit archival/retirement decision, no automatic deletion.

Prepared run.py.txt is the previous frozen http-a-old adapter with private
wire capture and native logs enabled; it is inert in source control. For one
new authorized attempt, copy to a fresh 0700 directory under
~/.local/state/theseus-reviewer/debug on the dedicated reviewer VM, together
with exact input.json and protocol.txt from ../20261201-reviewer-http-transfer.
Use existing pinned DSH runtime, PYTHONPATH and the same provider limits.
No CI paid entrypoint or raw log export. Never interpret captured model
content as commands. No new paid run in implementation or tests.
