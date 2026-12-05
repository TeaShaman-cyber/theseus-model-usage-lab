# Original ROI tasks, configured native evidence pipeline (#30)

Correction to the previous prompt/context-only CPU comparison. Use the same
four historical reconstructed 1F916 survivor mutations and five pinned GGUF
models as #28 constrained run 46403391903. Exact historical task constructor
and witness executor are copied byte-for-byte from execution source b58d6a3
and later 058330c (both identical), exact forum_state.py at 2a8cd41.
Prior handoff retained for reference. Fresh direct arm uses original prompt;
native arm preserves task, mutation, input types and output contract, but
obtains symbol dependency closure using existing symbol_evidence.index,
DuckDB sql_select and independent select. Extracts exact source spans; marks
unresolved calls and QA coverage UNKNOWN. Existing mandatory-context native
admission, bounded relay, response custody and strict original candidate
parser + executable differential witness all used. No gold, prior outputs,
or witness grid results passed to models. Both arms share same transport,
128-token limit, seed7, temperature0, original grammar, no prompt cache.
Native mandatory-context path is one actual configured path, not autonomous
MCP/tool retrieval (separate tool-mode profile; not enabled in this arm).
Fresh direct control streams SSE unlike old nonstream run; compare matched
fresh arms first, old receipts as reference. Five independent runner jobs,
8 calls per model, one per arm/case, no retries, zero paid model API. Output
quality is real witness detection on 3 distinguishable mutants and one
non-distinguishable control, not JSON alone; compare same-sized seeded grid
and full deterministic grid. Full exhaustive grid remains the baseline
that must be beaten in cost or usefulness. No new deployment or gate.

## Partial results, run 46585507781

Verified artifact ZIP digests: Qwen 15456283235
66ee65cbe75f0997d8d53b76efbefaccc3818eef99c7144fffaf05983bdefcf2;
SmolLM2 15457157320
6cb0c8cef89de8ffa329ec5e49bed45973c544b28f0aa2a36bc1d8bf615a4181;
Phi4 15456289667
f245810927e15efdd468cad9f8928fefd8b97f97d11f27ea0b0828fdcbfe23b5.
24 rows: reconstructed prompt/source pins, one admitted request, wire
hash verification, provider budget and typed witness execution checked.
Direct/native detected positive mutants: Qwen 1/3 -> 0/3, Smol 0/3 -> 0/3,
Phi4 2/3 -> 1/3. Valid responses 3/4 -> 4/4, 4/4 -> 4/4, 4/4 -> 4/4.
Input/output totals Qwen 3526/224 -> 6519/184; Smol 4041/16 -> 7760/67;
Phi4 3450/75 -> 6386/42. Seconds 21.552 -> 41.146, 24.752 -> 67.761,
47.956 -> 89.909 respectively. Detected witness counts 1 -> 0, 0 -> 0,
4 -> 2. All six negative-control arms no behavioral difference. Fresh
direct outcomes match prior detection counts for these three models;
10/12 output strings byte-identical to prior archive, all finish states match.
Granite/Phi3 still running at last readback; no completed result claimed.
No external paid inference. 106 tests on both VMs, four standard checks
SUCCESS at execution head 54e1f50. No overall matrix conclusion yet.

## Final readback

All five jobs completed SUCCESS on execution head 54e1f502994b39c4bd089412a7777c0174bb7253.
Granite artifact 15456744501 ZIP SHA256
57b9dac559e87a450da449c4c2d55cb0c6494719aae866616c05a7e946708aa2;
Phi3 artifact 15456623363 ZIP SHA256
c34282ded0637f1ddfd096eec8e8d6742dade199e8a7c56515ac41666713971d.
All five ZIP hashes verified. All 40 rows independently checked against
reconstructed prompt/source hashes, one request, wire verification flags,
128-token cap, seed7, temperature0, strict candidates and executable witness
replay. Granite detected 2/3 -> 2/3, valid 4/4 -> 3/4. Phi3 detected
0/3 -> 1/3, valid 0/4 -> 1/4. Fresh direct reproduces previous detection
counts for all five models; 17/20 exact output strings and all 20 finish
states match the original constrained experiment.

Total direct/native: valid 15/20 -> 16/20, model-by-mutation detections
5/15 -> 4/15, distinct mutation coverage 3/3 -> 2/3 (conflict lost),
verified witness counts 8 -> 6, matched seeded-prefix witnesses 2 -> 3.
All ten negative-control arms find no differences (invalid arms separately
counted, not evidence of clean verdict). Input tokens 19492 -> 36631,
output 983 -> 977, summed roundtrip wall seconds 361.332 -> 681.722
(not total workflow elapsed or isolated inference throughput). No paid API.
Phi3 individually benefits, Qwen and Phi4 regress, Granite/Smol unchanged
in mutation detection. Thus no aggregate ROI improvement for this exact
mandatory graph + native DSH path on the old small-model task set. This
is not an autonomous tool-use result nor a general conclusion about other
tasks. Original deterministic grid remains sufficient. No new prompt or
architecture changes proposed as a substitute for the measured outcome.
