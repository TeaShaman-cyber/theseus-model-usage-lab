# Source topology sensitivity (#23)

Counterfactual replay of the already verified Session Search experiment
019 and source-neighborhood replay at 2ae526a9a8d02d1a994d725cd4313155537c639e.
Hold all 39 message occurrences, text, identities, questions, gold IDs and
archived dense top-five ranking fixed. Change only how messages are
grouped into synthetic source containers: original, split each source by
message-position parity, rotate the middle message among three-message
sources (preserve sizes), singleton. Grouping rules are deterministic
and do not read gold or scores. These intentionally artificial conditions
are sensitivity controls, not newly authored conversations, natural
cross-repository workloads or independent held-out evidence.
Rebind every candidate by exact text to all original message identities
in the current grouping. Verify archive hashes, compare direct dense
and original neighborhood selections with prior replay.
Compare full reading, dense top five directly, expansion from one,
three or five dense candidates, and first up to three candidates from
the same top-five that add at least one new source. Diversity consumes
no additional ranked candidates beyond those five. Fixed policies, no
gold-dependent stopping or adaptive tuning. Measure complete witness
pairs and occurrences/body bytes; exclude metadata, transfer, retrieval,
validation and model costs. Include exact and absent controls. Eight
focused RED/GREEN tests. No new embeddings, model inference, actual
retrieval, infrastructure mutation or production policy promotion.

## Observed results

Completed 72 query panels (18 questions x 4 groupings), 432 policy
records. Positive questions comprise eight bilingual topic pairs.
All 16 required pairs are colocated in original and separated in each
counterfactual grouping. Direct dense top-five ranking and its 23/32
witnesses, 7/16 complete pairs and 7842 occurrence-body bytes remain
identical across all groupings. Full 32/32, 16/16, 51488 bytes.

| Policy | Original | Split | Rotated | Singleton |
| --- | ---: | ---: | ---: | ---: |
| Dense direct 5 | 7 | 7 | 7 | 7 |
| Dense 1 + neighborhood | 13 | 0 | 0 | 0 |
| Dense 3 + neighborhood | 15 | 6 | 7 | 6 |
| Dense 5 + neighborhood | 16 | 8 | 8 | 7 |
| Diverse <=3 + neighborhood | 16 | 6 | 8 | 6 |

Cells are complete witness pairs /16, not model-answer accuracy.
Body bytes for dense3 expansion: 10850/6622/13430/4783.
Diverse <=3 expansion: 13272/6622/14691/4783.
Dense5 expansion: 20697/12606/23276/7842.
In the original grouping diversity recovers one extra complete pair
over fixed top-three, at higher text cost (13272 vs 10850).
With rotated sources diversity recovers 8 instead of 7 pairs but
requires 14691 vs 7842 bytes for direct dense5, for one extra complete
pair. With split or singleton sources the diversity policy does not
improve fixed top-three. No evidence of universal gain.

The source topology is a material condition of neighborhood utility:
a one-seed strategy cannot recover both separated witnesses here.
This is a demonstrated limitation, not a population-wide estimate.
All groupings are synthetic counterfactuals of one prior collection;
rankings and text unchanged. No new hosted embeddings, model calls,
live retrieval, token/latency measurement, or production modification.
Eight focused tests passed. Keep neighborhood expansion as candidate
discovery, not completeness. Next compare question-conditioned
cross-source acquisition against fixed-depth and diversity controls
on newly authored material with separately verified source roles and
actual acquisition/validation costs. Do not select a policy using this
panel and claim independent validation.
