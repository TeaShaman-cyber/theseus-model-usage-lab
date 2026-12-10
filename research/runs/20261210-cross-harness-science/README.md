# Cross-harness scientific reliability, 2026-12-10 (#30, #38)

## Scope and provenance

FreeHand: upstream 0.1.5, ee2e106f0b998cc4c8ed27fa0615e4aa757686af. Prior seven mechanisms also reproduced on 0.1.4 (114545c3dfeaaa4c89a002c44178c88658ffd7d1); the two new FreeHand witnesses were executed on 0.1.5 only.

DSH: actual published native 0.2.2-rc.5 on Reviewer Lab, Node 24.20.0, Python 3.12.3, isolated temporary native home, read-only tools, loopback scripted provider. Relay implementation under test: 96499769eb4067d6346daa9397312ca0aa51a5a6; before patch d0f2352776376721b600ae7c0f72459e59f0f896. No real inference, billing, production configuration or external telemetry writes.

## New FreeHand reports

- https://github.com/microsoft/FreeHand/issues/476 — Anthropic-to-Chat conversion interleaves a user image between two tool results. Deterministic role order assistant/tool/user/tool vs required assistant/tool/tool/user. No real provider rejection tested.
- https://github.com/microsoft/FreeHand/issues/477 — Forced Copilot compaction injects max_output_tokens rejected by the Copilot adapter itself; zero SDK bridge requests. Distinct from existing #319 tool-history serialization issue.

Both reports include runnable tests and exact pin, independently read back OPEN.

## Own shared relay: RED / GREEN

Before repair, actual loopback relay delivered a multi-choice response to both DSH and FreeHand, while the final journal recorded capture_status ERROR and no final artifact. DSH admission also forwarded n=2; FreeHand admission already rejected it. Five tests, three failed subtests. No claim that normal journal I/O failure is itself the same protocol defect.

The patch rejects multiple choices or a nonzero/invalid choice index in the shared stream decoder before delivery, and rejects n other than integer 1 (or absent) in repository request admission. Normal single-choice requests still work. Complete streams with missing usage retain null usage, not zero. EOF before DONE is not a completed response. A second choice arriving in a separate chunk is rejected as well. The shared parser guard does not change model prompts, reasoning effort, tool allowlist or provider selection. Experimental branch only, no promotion.

## Actual native runtime comparison

See native.jsonl, produced by cross_harness_native.py with the exact installed binary. Eight runs, one provider request each:
- Normal: native and guarded final A; native counts 12 input, 2 output, 14 total; relay agrees.
- Missing usage, complete stream: native completed with zero counts; guarded native status also shows zero, but relay usage=null and final custody SAVED. Task completion and measurement completeness are separate. Use external usage evidence, not native zero, for quantitative analysis.
- EOF after finish_reason but before DONE/usage: direct native reports completed, exit 0, A, zero tokens. Guarded native exits 1 with transport error; relay stream_done=false and no final receipt.
- Choice 0 A followed by choice 1 B in separate chunks: direct native returns AB, exit 0, completed. Guarded native exits 1, no accepted final. Malformed for a single-choice profile; no claim that every provider always uses this sequence.

## Recovery, identity and duplicate items

- Native recovery after provider HTTP 400 on the second request (after actual read tool completion): first process exit 1, explicit resume with same session ID exit 0. Provider-facing history contains original user marker, new continuation marker, exactly one tool result with original call ID. See resume.jsonl and cross_harness_resume.py. This is a controlled provider rejection/restart, not abrupt OS crash or manual editing of the native session store.
- Re-created relay with retained custody: old identical history cannot be dispatched again; new distinct history in an explicitly new phase produces a separate immutable directory. Old bytes unchanged. Both phases have local request_index=1; this field is not global identity. Join by run/trace identity and logical_id, never index alone. Concurrent independent writers and cross-host durability not established by this sequential check.
- Ordered context projection records one removed suffix occurrence when [X,X] becomes [X]. This verifies occurrence-aware suffix accounting, not an arbitrary edit-script reconstruction.

## QA and scientific admission

290 Python tests PASS (22.919 s, Reviewer Lab); 3 Node scope tests PASS; git diff --check PASS. Added eight cross-harness tests in test_cross_harness_science.py. Prior main-VM run was 287 before three added tests. No production deployment. Raw FreeHand and DSH findings must be distinguished from mitigation in the external relay. In particular, native DSH status usage remains zero for missing usage even with relay; external usage completeness must remain explicit.

Remaining unknown: abrupt process death after native tool completion, direct manual edits of DSH session storage and competing native session writers. DSH read-only review profile excludes state-changing Bash calls; that does not prove its general runtime has no side-effect recovery bug. Do not equate passing the provider-error resume control with crash safety. Earlier retained lifecycle qualification covered explicit budget stop/resume, not hard crash. No DSH upstream issue publication in this iteration. Prior experimental trajectories require trigger-by-trigger adjudication, not blanket invalidation.
