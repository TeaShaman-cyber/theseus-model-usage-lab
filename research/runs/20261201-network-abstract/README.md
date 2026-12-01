# Network policy abstraction pilot (#30)

Method reference: Brain CLI fork tooling f3a06346f07e487d91742e8f2b1315cc4c8bc6d8,
qa/codegraph/README.md, intervals.sql, obligations.sql: source-pinned projection,
independent relational checks, concrete runtime witnesses. Here the projection
is a small manually derived timing model, not an automatically generated Python
CFG or a proof of implementation refinement. Do not equate it with the full Go
SSA analysis. Other Brain CLI worktree modifications were not changed.

Source: eca78d3adcd4fc58ac7231e8e890402ba341528b. `native_comparison.py`
(provider_connection, do_POST), `stream_evidence.py` (read_sse), historical
`20261201-reviewer-buffered-transport/run.py.txt` (600s body deadline, 650s
native process timeout). Current socket timeout 45s also applies to header/body
reads. Source code checks the body deadline after nonempty readline returns;
EOF and read exceptions bypass that check. The model omits the outer process
watchdog, connection setup, writes, buffering, retries and concurrent sessions.

Candidate policy (not implemented): independently configured header and idle
budgets (300s in this illustrative grid), hard body deadline 600s, strict DONE
as before. Values motivated by Hermes upstream 3607a438dd14c1ac893e9d4141b05aa4b71792a2
(proxy/server.py, agent/process_bootstrap.py), not recommended defaults yet.
All simulated gaps represent complete line arrivals or terminal EOF/reset,
no sub-line bytes. Valid nonterminal lines precede final done/eof/malformed/reset.
Each schedule uses a constant gap; all headers and gaps are positive; deadlines
are measured from headers, not request dispatch. Reset/error classification
is deliberately coarse. No inference about actual provider frequencies.

DuckDB v1.5.5 pinned executable SHA256
3d33b1df037cb049155c393778df7853fafb23e9d49d7c9cacdde4dd67155788.
480 synthetic schedules x2 policies = 960 SQL rows, all agree with independent
iterative Python oracle. 14 vs 56 complete, 42 additional completions, 0 lost
completions in this grid. Longer waiting is a tradeoff; this is not a measured
availability improvement or a latency/cost optimum. Five model tests pass.

Seven real loopback HTTP witnesses use original StreamEvidence/read_sse,
scaled socket timeouts and synthetic SSE. Short .12s socket timeout fails
both .35s delayed header and delayed body; .8s succeeds for both. With body
budget .08s and socket .8s, current read_sse raises TimeoutError only after
~.35s when line arrives; late EOF after a valid finish returns incomplete
without timeout despite ~.35s duration. Missing DONE still incomplete, never
false success. Measurements are test-host timings; classification is asserted.
These are decoder/HTTP boundary witnesses, not full native DSH integration.
No external HTTP or inference calls, no production transport changes, no paid
retries, no private SSE content. Next prove candidate cancellation on real
blocking reads while preserving original wire custody; then model lifecycle and
rate-limit transitions separately and test actual full relay on same traces.

Reproduce from exact source tree with this directory present:
```
cd research/runs/20261201-network-abstract
python3 -B -m unittest test_model
python3 -B model.py > /tmp/network-schedules.json
cmp schedules.json /tmp/network-schedules.json
python3 -B loopback.py
sha256sum -c SHA256SUMS
```

## Replay-tool maintenance

2026-12-01: simplified/hardened replay source (loopback.py) for
Sonar. Original scripts and manifest remain at 2dcfd0d6fe5190d85802012ed1c7dc5d7099f608;
recorded observations, source pins and receipt bytes are unchanged.
The current manifest identifies maintained replay scripts; source.sha256
(where present) describes the historical source, not a later working tree.
Do not rerun paid calibration from this maintenance revision.
