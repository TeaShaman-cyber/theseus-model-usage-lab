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

## Observed results

All 18 dense top-five rankings independently recalculated; original
source, vector archive and raw provider response hashes verified. Every
archived candidate occurrence exactly matched the frozen source roster.
Lexical ranks are retained original observations, not newly executed
lexical queries. The nine policies use the same 16 positive queries.

| Policy | Required IDs /32 | Complete /16 | Occurrences | Unique text bytes | Source body bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Full | 32 | 16 | 624 | 45648 | 51488 |
| Lexical recall 5 | 7 | 1 | 57 | 4420 | 5112 |
| Dense 5 | 23 | 7 | 87 | 7024 | 7842 |
| Archived hybrid 5 | 21 | 6 | 89 | 7114 | 8231 |
| Alternating 5 | 21 | 6 | 90 | 7068 | 8273 |
| Lexical 1 + source | 8 | 4 | 75 | 5990 | 5990 |
| Dense 1 + source | 26 | 13 | 51 | 4300 | 4429 |
| Dense 3 + source | 30 | 15 | 132 | 10356 | 10850 |
| Alternating 3 + source | 28 | 14 | 213 | 15784 | 16744 |

One dense seed with source expansion recovers six additional complete
pairs and three additional witness IDs versus five isolated dense
groups, with 38.78% fewer unique text bytes (43.52% fewer source body
bytes). Three dense seeds with expansion reach 15/16 complete pairs
at 21.07% of full source body bytes. These counts exclude metadata,
query/embedding acquisition, candidate transfer and validation costs;
they are not measured token or end-to-end latency reductions.
All policies found both IDs on the exact control. The absent control
returned no relevant witness IDs but dense-one expansion brought 12
irrelevant occurrences; dense-three brought 18. Expansion does not
establish sufficiency and can amplify noise.

The fixture was expressly authored with both required witnesses in the
same source conversation. This favors source-neighborhood expansion;
do not infer the result for separated/cross-repository dependencies.
The 16 queries comprise eight bilingual topic pairs, not independent
population samples. Retrospective experiment with known prior baseline,
not held-out proof. No new hosted embeddings, model inference, actual
live retrieval, production mutation or paid resources. Future independent
comparison should separate same-source and cross-source witnesses,
include a misleading source neighborhood, and count retrieval plus
verification costs against a fixed baseline. No production promotion.
