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
