# Source-neighborhood evidence discovery (#23)

Retrospective transfer from Session Search experiment 019, a fictional
36-distinct-text / 39-occurrence corpus of ten conversations, 16 bilingual
positive queries and two controls. The original top-five results were
already read; no prospective or independent relevance claim. Reuse the
committed BGE-M3 vectors and archived lexical ranks without new requests.
Recompute all 18 dense top-five rankings, verify the original source and
raw embedding hashes, and bind every returned occurrence to the fixture.

Compare full reading, recorded lexical recall, dense and hybrid top five,
fixed alternating lexical/dense top five, and complete source conversation
expansion of the first lexical result, first dense result, first three
dense results, or first three alternating results. Expansion uses every
occurrence's actual source identity, not gold labels. No tuning or
gold-dependent stopping. Read all messages of selected conversations
once per query. Gold is used only for evaluation. Count required source
IDs, complete pairs, irrelevant occurrences, total source body bytes
and distinct text bytes. These are replayed body sizes, not tokens or
actual retrieval/network latency. Source-linked grouping and complete
fixture are explicit assumptions; no general completeness guarantee.
Seven focused RED/GREEN tests. No production changes, live retrieval,
model inference, credentials or new infrastructure.
