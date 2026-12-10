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

## Observed results

| Arm | Exact responses | Input tokens | Output tokens | Sum model seconds |
| --- | ---: | ---: | ---: | ---: |
| Full inventory | 4/4 | 8327 | 491 | 12.877 |
| Scoped inventory | 4/4 | 2944 | 392 | 11.250 |

Metadata bytes 15696 versus 3275 (-79.13%); input reduction 64.65%.
All eight HTTP200/DONE/stop, exact responses and source identifiers,
explicit cached_tokens=0, matched same-key billing readbacks, zero
reported monetary cost, combined observed quota debit 11271.
One realization per condition, reused calibration questions, unknown
effective upstream and effort. Timing is descriptive only.
The proof obligation is projection equality against an independently
supplied current authority and requested scope, not the digest alone.
A self-consistent incomplete authority passes its own verification;
incorrect role metadata and undiscovered semantic dependencies remain
outside the guarantee. No external retrieval, natural-language scope
selection or production change. Raw SSE not retained, digests are
recorded observations.

Frozen source and 12 focused tests verified on both VMs. Sanitized
receipts transferred to primary VM, hash and all eight receipts checked.
Next discriminator: independently authored collection with cross-role
dependencies, ambiguous scope and imperfect metadata. Compare explicit
scope-resolution/expansion against a full context baseline and charge
every additional acquisition and model call. No automatic promotion.
