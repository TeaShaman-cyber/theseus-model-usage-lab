# Scoped inventory calibration (#23)

Reuses the four authored document-coverage cases and exact selected document
bodies from e236c9465e4dd957d9c229e504d273388b305841. Not a new held-out task
collection. Same prompt, source revision digest, declared candidate halls,
required roles, coverage status, and bodies within each pair. The sole
difference is all 25 inventory records versus all records relevant to
the declared scope and roles. No record within that scope is summarized,
including unavailable records and conflicting revisions. Both envelopes
have identical metadata fields except their records array. Coverage
means availability, not agreement.

The verifier receives the current inventory and question scope independently
and recomputes the exact projection. Digest identifies that supplied
inventory, not an independent proof of its truth or completeness.
Twelve RED/GREEN tests include omitted missing and conflicting records,
stale inventory, wrong scope/role, changed availability, incorrect
coverage label, ambiguity, duplicate IDs and a counterexample: an
incomplete authoritative input can produce a self-consistent packet.
Whole inventory remains available outside model context. No claim about
unknown dependencies, inaccurate metadata or real-world completeness.

Frozen before inference: four matched pairs, eight requests maximum,
DeepSeek 1017, automatic subscription-only NanoGPT, requested low effort,
cap 1024. Same exact answer and source IDs as prior calibration. No actual
tools, retry, paid fallback, external document retrieval or production
change. Measure input/output tokens, billing readback, quota, cache,
exact answers and descriptive latency. Do not repair answers.
