# Native reviewer live comparison, third bounded pair

Issue #30. Exact execution head 864ffa4dfd4d4d2a2b9cbc037625bcff22817004.
Same synthetic 25-line fixture, DeepInfra model, task and limits as the
previous native pilot. No retries or fallback.

File arm COMPLETED, independently correct BUG at line 14, one correlated
native read, two model calls, 1627 input and 215 output tokens (116
reasoning), 5.302 s, estimated USD 0.00011314688.
SQL arm INCOMPLETE, one tool executed, second proposal rejected by a
ValueError before execution, two model calls, 1490 input and 87 output
tokens, 4.043 s, estimated USD 0.00006208888. Exact cause UNKNOWN:
prior relay did not distinguish SQL argument errors. No verdict.
These costs are provider estimates, not reconciled debits.
The two arms cannot yet support an efficiency comparison.

Independent Tempo and Langfuse readback: file trace
0d8322c6ed1404a7911fca6735550004 has four spans, both native EVAL scores true;
SQL trace 87641a9d59175cc280340ca2e93b54cc has four spans, both scores false.
SQL MCP tool was projected as unknown in the existing trace allowlist;
this limits attribution, not correlation of tool calls.
Both fixtures unchanged.

Follow-up ac3713573232523eca5b2d109a1a444e6149ed88 adds typed SQL argument
rejection codes and explicit inclusive range semantics to tool descriptions.
RED reproduced diagnostic loss, GREEN 58 tests pass on both VMs and
both native keyless arms complete. No limits or data permissions widened.
No claim that this repairs the unknown specific live SQL rejection.
No new inference after the two sessions, graph extension unchanged.
Next: validate live SQL on the corrected diagnostic path with a fresh
bounded experiment, rather than repeatedly rerunning the successful file arm.
