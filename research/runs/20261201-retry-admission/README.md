# Retry admission: one dispatch per invocation (#30)

Base 913ae5c6d0c4cc15f069a4fcf89004c9750e55ab.
Research-only prototype, not wired into the live relay or provider clients.
Extends network-lifecycle's indistinguishable RemoteDisconnected histories.
Reference: RFC 9110 section 9.2.2, https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2.
BFS technique and source evidence: ../20261201-network-lifecycle.

## Invariants and scope

Within one invocation by a trusted single-owner supervisor, the request
body/path are immutable; the absolute monotonic admission deadline is never
renewed; there are at most two connection starts, and at most one POST
dispatch. Only ConnectionRefusedError from explicit connect before request
is eligible for the second reserved start. All other connect errors stop.
Once request() is entered, even the same exception class is ambiguous;
neither an HTTP status (including 429 and 503) nor an absent response grants
retry authority. The connection and observed response are explicitly closed.
HTTPConnection automatic reconnect is disabled before dispatch.

RESPONSE_OBSERVED means headers received, not successful review, complete
SSE or settled billing. The trusted factory is a synthetic loopback test
seam; the experiment changes test ports to inject refusal, not a permission
to change providers. The deadline bounds admission checks, not DNS, TCP/TLS
handshake, request writes, full response reads or scheduling latency.
The prototype assumes a finite trustworthy clock and ordinary connection
close semantics. It has no durable logical-request ID or cross-invocation,
cross-process, crash or concurrency deduplication. No claim of global
exactly-once execution. The number of starts and whitelist are conservative
experimental choices, not deployed policy or spending authorization.

## Evidence

RED: budget-only admission falsely allowed AMBIGUOUS, RESPONSE_OBSERVED
and UNKNOWN; the missing executor also failed its tests. GREEN: 11 tests,
including actual local refusal then one POST, two refusals and zero POSTs,
200/429/503 all with one POST, disconnect before response with either zero
or one synthetic effect (one POST in each), deadline expiry before and
after connect, same exception across the dispatch boundary, and invalid
budgets. Timeout/dispatch exception and clock boundary controls use
injected faults, not real provider failures. No external inference.

Python and DuckDB agree on 60 finite admission truth-table cells.
BFS checks a manually specified finite transition system (not full code
verification): candidate 30 states, 39 edges, no violation of bounded
starts, one dispatch or no reservation after expiry. Three deliberately
incorrect policies produce shortest counterexamples in 7, 2 and 5 events.
These are policy negative controls, not a mutation score for all Python.

Reproduce with Python 3.12 and DuckDB:
    python3 -B -m unittest -v test_admission
    python3 -B model.py | diff - model.json
    sha256sum -c SHA256SUMS

Next: integrate ownership and deadlines under existing tests, separate
new logical model turns from retries, and define durable dispatch identity
and recovery before enabling any automatic provider retry. Existing
Sonar gate must pass for promotion; no change or bypass here.

## Replay-tool maintenance

2026-12-01: simplified/hardened replay source (admission.py) for
Sonar. Original scripts and manifest remain at 2dcfd0d6fe5190d85802012ed1c7dc5d7099f608;
recorded observations, source pins and receipt bytes are unchanged.
The current manifest identifies maintained replay scripts; source.sha256
(where present) describes the historical source, not a later working tree.
Do not rerun paid calibration from this maintenance revision.

Follow-up simplification at source base 0dc71247fffa37679520356d1cf6b15b37ede56a;
original receipts are unchanged.
