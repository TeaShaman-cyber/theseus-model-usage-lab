# Mandatory context — 8192-token contrast

Issue #30. Owner authorized one paid native DSH rc.5 session, same
public historical packet and protocol, same DeepInfra V4.1-Flash-1017
low reasoning, no tools. Only configured output cap changed 2048 ->
8192 (both admission and native runtime). Execution head 50fc00d;
production code unchanged from 29fc327. Packet and prompt SHA match
previous run exactly. Provider reported one extra input token and
6272 cached tokens versus zero before; cache conditions not matched.

HTTP 200, complete SSE, finish length, native max-tokens exit 1.
6434 input, 8192 completion all reasoning, zero final content chars,
59.618 seconds, provider estimated USD 0.00244276368; actual debit
not reconciled. No retries, tools, fallback or final verdict. Neither
run establishes review quality or semantic reasoning repetition.

Both telemetry exports 200; independent Grafana readback two error
spans, model outcome budget_exhausted, reasoning 8192. Langfuse
readback confirms exact usage, completion integrity false, tool
integrity true vacuously. This is a bounded contrast, not proof
that all reasoning budgets fail. Next isolate reasoning off on
unchanged packet, not further blind budget escalation. Archived
run.py.txt is paid experimental code, not an automatic runner.

The archived source is preserved byte-for-byte as inert text; its
original CLI accepted arbitrary receipt paths and is retired, not a
production runner. Do not execute it automatically.
