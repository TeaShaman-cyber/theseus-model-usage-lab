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
