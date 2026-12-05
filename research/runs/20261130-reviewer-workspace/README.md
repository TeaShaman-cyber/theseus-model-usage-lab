# Context calibration completion and native evidence workspace

Issue #30, 2026-11-30. Two new direct DeepInfra calls (no retries) complete
the a pair interrupted in 20261130-reviewer-context-ab. Exact execution
head 1e58d1d4b81280df6aa718d63278acbef4a85228. Original prompt hashes and
independent Boolean witness checked before execution. Original failed
attempts remain unchanged. Both new a attempts complete and correctly
report BUG at line 59. Earlier b pair correctly reports target CLEAN.

| Case | Evidence | Input | Reasoning | Output | Cached input | Seconds | API estimated USD |
|---|---|---:|---:|---:|---:|---:|---:|
| a | full | 1635 | 171 | 204 | 1536 | 2.12 | 0.00007419384 |
| a | selected | 253 | 114 | 150 | 0 | 1.351 | 0.000068894 |
| b | full | 1647 | 204 | 248 | 1152 | 2.67 | 0.00012480888 |
| b | selected | 265 | 81 | 125 | 0 | 1.206 | 0.00006272 |

Both new traces independently read back in Tempo and Langfuse; both EVAL
completion true, tool integrity vacuous. New reported cost USD 0.00014308784;
actual debits and cost of two original interrupted a calls remain unknown.
Known-invariant calibration only; not blind general review or a matched
cache/latency experiment. The b pair is from the prior execution revision.

## Native workspace pilot

Existing published DSH 0.2.2-rc.5, Node 24.20.0, DuckDB CLI v1.5.5.
Native MCP client attaches one stdio adapter in a dedicated, local keyless
profile. Model-facing operations are catalog, literal search and bounded
read; no arbitrary SQL, file paths, write operations or new production
permission. Source SHA checked when creating each disposable database.
Read-only database, external access disabled and configuration locked;
fixed query templates, literal search hex encoding, range and result caps.
Source coordinates and text independently verified. Database file hash
unchanged. All other resource discovery tools disabled. The agent runs as
nobody with a scrubbed environment and loopback model endpoint.

Initial native smoke rejected six exposed tools (three resource helpers
in addition to the three desired MCP tools); 96ff3b3 restricts the profile
to exactly three. On each fixture scripted model requested catalog, then
search for seconds, then range derived from the returned assertion location.
Actual native tool calls/results correlated 3/3, four mock model requests,
correct 56–60 evidence, completed session. No model inferred a query or a
verdict in this test: scripted tool decisions only.

Sonar flagged shared /tmp HOME in original CLI adapter. Fixed 784c615
by disabling CLI startup config (-no-init) and dropping shared HOME.
Rerun on reviewer VM at 784c615 produced byte-identical workspace-keyless.txt
(SHA256 861ea8408283d20d76be7bc1395027e6908b1effa8f45f9479348ecf181feaeb).
50 tests passed on both VMs, including actual DuckDB negative controls;
the native workspace pilot is an explicit local smoke, not a hosted CI
gate. CLI-dependent test skips if the pinned CLI is absent.
No new model connection or judge. No arbitrary SQL capability exposed.

Reproduce keyless from reviewer checkout with existing pinned binary and
/usr/local/bin/duckdb v1.5.5:

```sh
python3 -B -m unittest discover -s research/deepseek-harness -p 'test_*.py'
python3 -B research/deepseek-harness/workspace_keyless.py /path/to/dsh
```

Archive run_a.py is historical paid execution source, not a command to
rerun. SHA256SUMS covers receipts and exact runner. Native MCP adapter is
fixture-only; not a production-ready general server. Real model autonomous
tool choice, multi-file retrieval, quality and total inference overhead
remain unmeasured. Next compare native read/search vs SQL evidence selection
with real model, matched independent holdout and bounded model calls.
