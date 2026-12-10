# Crash-window experiment with independently counted effects (#38, #30)

2026-12-10. Motivated by the question on microsoft/FreeHand#473 and Cellaflow's publicly documented method, pinned https://github.com/cellaflow/cellaflow-benchmarks/tree/1f87bf4ff8bb3091ef41bb3ff23dca6419dc48d5 (read-only inspection; no direct code reuse, no license declared in GitHub metadata, no replication of its published benchmarks yet).

FreeHand 0.1.4 114545c3dfeaaa4c89a002c44178c88658ffd7d1 and 0.1.5 ee2e106f0b998cc4c8ed27fa0615e4aa757686af, Python 3.14.10. Unmodified native interactive Agent; upstream fakes for deterministic Responses API. Run freehand-effect-ledger.py with PYTHONPATH=src:tests from each pinned upstream checkout using its test Python. Separate loopback HTTP destination appends and fsyncs each operation attempt before response. No real service or model. Stable synthetic operation ID, independently recorded applied effect count, no local effect file. Canned model policy invokes only when tool receipt is absent; otherwise stops. Warm-up completed and native session ID verified unchanged on resume, task retained on disk. Explicit supervisor continuation is neutral, not a command to repeat the operation. Exit 73 via tool_end observer, before normal transcript checkpoint. Control no-crash row is a gate. Three repetitions per scenario per revision.

| arm | trials across both pins | destination attempts per trial | applied effects per trial |
|---|---:|---:|---:|
| no crash | 6 | 1 | 1 |
| crash, non-idempotent destination | 6 | 2 | 2 |
| crash, deduplicating destination | 6 | 2 | 1 |

All crash cases lacked persisted receipt before resume; all resumed same native session, exit 0. Initial pilot without warmup was superseded because native state identity could not be established. Results above are the stronger rerun only. The repeated model decision follows the stipulated evidence-aware scripted policy, not autonomous real-model behavior or a harness-level automatic retry. Destination dedup control uses one stable semantic ID, not native FreeHand deduplication. No claim of production frequency or universal exactly-once. A destination that accepts a stable operation ID can prevent repeated application even if attempts repeat; external reconciliation or explicit UNKNOWN remains important where no such support exists.

DSH 0.2.2-rc.5, Node 24.20.0, Python 3.12.3, existing read-only reviewer profile unchanged. Actual native process SIGKILL after the next model request already contains completed read result, before that request receives response. Same session resumes, original read receipt still visible in all 3 trials, no new read request from scripted model. See research/deepseek-harness/cross_harness_read_crash.py and dsh-read-crash.jsonl. This is a later cut point, not the pre-checkpoint FreeHand tool_end cut; no irreversible DSH action tested, no direct ranking. Previous HTTP400 controlled recovery test is separate. Need an isolated purpose-built tool fixture for exact matched effect test, without changing production reviewer permissions.

No upstream source modifications, live inference, production effects, or external dataset copied. Future collaboration: harmonize crash cut points, destination ledger, operation ID and retry policy; distinguish attempts, committed effects, unknown outcome, recovered receipts and task completion.
