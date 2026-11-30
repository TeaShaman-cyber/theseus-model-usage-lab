# Graph evidence synergy — 2026-11-30

Issue #30. Reuse LocalLab #363 finite recursive UNION and Dreaming Worker
#158 scoped evidence and counterevidence closure. No extension, model
inference, external publication or production tool permissions.

Synthetic fixed three-file Python fixture. AST direct-call candidates,
explicit unresolved calls, authored QA links and executed positive/negative
witnesses. Old QA status is a synthetic negative control, not a real
historical execution. Revision binds all three source texts.

DuckDB 1.5.5: 10 nodes / 13 edges (including duplicate, irrelevant and stale
controls). Literal SQL search for seconds returns entry.accept only;
315 serialized row bytes. Recursive UNION returns six distinct nodes,
1794 serialized row bytes: entry.accept, checks.check, checks.numeric,
qa.ordinary PASS, qa.boolean FAIL, external:isinstance UNKNOWN.
All five authored required nodes present. No stale or unrelated row.
Exact independent Python closure agrees. Graph evidence is larger than
lexical selection here but includes the missed counterevidence. Not a
token saving or model accuracy claim.

Negative controls: result cap, missing edge (SQL and Python agree on
incomplete graph), wrong revision, invalid arguments. Coverage flag
means only authored fixture obligations; unresolved calls remain
explicit, not a proof of semantic completeness or code correctness.
AST resolution supports only the simple fixed fixture, not arbitrary
Python dynamic dispatch. QA relation labels are authored, not inferred.

Native DSH rc.5 via the existing isolated stdio MCP transport: one
impact tool scoped to changed symbol entry.accept, limit 1..32, fixed
read-only SQL, no arbitrary SQL or path arguments. Two scripted model
requests, one correlated actual tool result, exact source rows,
completed session and unchanged DB. Known MCP names now allowed in
local trace projection; unknown names still redacted. Trace projection
only, no external telemetry in this pilot.

Source head 6b6b46aa5bb40013d491ff2ceccc86a518f27a9c; 64 unit tests
passed on both VMs, graph smoke byte-identical to earlier 2c1ea04 receipt.
Old line workspace smoke passed at 2c1ea04. Reproduce with existing
pinned DSH and governed DuckDB CLI:
```sh
python3 -B -m unittest discover -s research/deepseek-harness -p 'test_*.py'
python3 -B research/deepseek-harness/graph_keyless.py /path/to/dsh
```
SHA256SUMS covers the native graph receipt. Real autonomous graph
navigation, general repository extraction, QA ingestion and model
review quality remain unmeasured. Next: choose a real historical
multi-file change and derive a bounded dependency/QA evidence snapshot.
