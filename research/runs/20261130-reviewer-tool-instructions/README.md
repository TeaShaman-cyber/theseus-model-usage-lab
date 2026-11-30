# Evidence tool instructions and historical impact wire test

Issue #30. Pinned native DSH 0.2.2-rc.5, DuckDB 1.5.5. The installed
MCP client supports initialize.instructions and registers the attributed
literal section in systemPrompt (server-context.ts and connection.ts).
Three scoped guidance variants: line workspace, synthetic graph, frozen
historical impact. Server guidance is not an authority grant; SQL templates,
read-only DB, source pin, and argument validators still enforce scope.
The profile caps attributed server instructions at 2000 UTF-8 bytes.

At f93e33db34ab22d7b068522fca7060a69d4992c8, 72 tests passed on both VMs.
Native line and graph mocks completed and their receipts remained byte-identical
to the earlier reference. Both check exact attributed instructions once per
outbound system context. Historical impact uses one fixed read-only tool
and a pinned public calibration packet, not live repository traversal.
Native historical mock: two requests, one correlated actual tool result,
930 bytes of guidance exactly present in system context on both requests;
19950-byte canonical packet reproduced from the tool result by exact SHA256,
11 segments, UNKNOWN completeness and QA coverage, database unchanged.
The original reviewed revision is preserved; no later fix, Codex finding,
or witness is exposed. Target was selected with known historical finding;
this is not held-out evaluation.

The native smoke uses a scripted model and does not establish that a real
model follows the instructions or discovers the defect. No paid calls,
new credentials, model permissions or external trace exports. The live
relay still has independent policy admission checks; recovery after a
rejected live proposal remains unverified. Historical tool returns the
entire precomputed packet; dynamic symbol selection remains experimental.

Reproduce from repository root with the pinned CLI and DSH binary:

```sh
python3 -B -m unittest discover -s research/deepseek-harness -p 'test_*.py'
python3 -B research/deepseek-harness/historical_impact_keyless.py /path/to/dsh
```

The historical receipt is the local native keyless result at f93e33d.
The workflow now also exercises line, graph and historical tool instructions
in the existing hosted keyless job; no paid workflow change.
