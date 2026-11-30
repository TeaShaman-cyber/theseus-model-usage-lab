# Mandatory context — first real historical model run

Issue #30. Exact execution head 29fc3270c047cc8c91da258304f81158413e66fe.
Explicit owner authorization, one native DSH rc.5 session, DeepInfra
DeepSeek-V4.1-Flash-1017, low reasoning, 2048 output cap, no tools,
no retries or provider fallback. Existing mandatory-context prompt and
frozen public historical packet, exact SHA checked on outgoing wire.
Gold/witness/future fix not sent.

Result INCOMPLETE. HTTP 200, complete SSE, finish length, native
max-tokens terminal and exit 1. Provider reports 6433 prompt, 2048
completion, all 2048 reasoning, zero final content chars, cache 0,
estimated USD 0.001232546 (actual debit not reconciled), 15.809s total.
No tool proposals or tool execution. No semantic verdict to adjudicate.
Budget exhaustion is observed; cause of reasoning length and model
review quality remain unknown. No automatic cap escalation.

Both OTLP exports HTTP 200. Independent Tempo readback showed two
error-status spans, model outcome budget_exhausted, reasoning 2048.
Independent Langfuse readback confirms exact usage and completion
integrity false; tool integrity true vacuously (no tools).

run.py.txt preserves the one-shot experiment adapter; it is historical
evidence, not a new production runner. Do not execute it automatically:
it makes a paid request. Next controlled contrast could use the same
packet and larger fixed output cap, or reasoning off, one factor at
a time. No claim that either will succeed.

The archived source is preserved byte-for-byte as inert text; its
original CLI accepted arbitrary receipt paths and is retired, not a
production runner. Do not execute it automatically.
