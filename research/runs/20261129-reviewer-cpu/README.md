# Reviewer CPU pilot A: negative discrimination result

Issue #28; source 69dc697594d0a379f71e9d6b44518f226bc1f4c7.
[Hosted run 46321149187](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/actions/runs/46321149187), success; artifact 15334176614, provider archive digest sha256:37b55228636b825e9ffe20bd3d88291d3bcb20a2be26af57127a0ce3022fed8d. Independently downloaded, all eight file hashes verified and summary replayed on exact source on exe.dev. The replay checks receipt identity and outcome counts; it is not independent tokenizer replay.

Qwen2.5-0.5B-Instruct, pinned revision 7ae557604adf67be50417f59c2c2f167def9a775 and weight hash recorded in receipt. All 12 completions reached EOS and produced exactly BUG. Both raw and enriched: TP=3, FP=3, TN=0, FN=0. No abstentions or invalid outputs. Enrichment did not improve discrimination in this small synthetic pilot. Raw 920 input tokens / 4.6552 s generation; enriched 1079 / 5.3386 s. This is not a statistical generalization or historical PR benchmark. The all-BUG classifier is a trivial baseline with identical scores.

Actual runner: 4 CPUs, AMD EPYC 9V45; 16,760,320,000 B RAM; free disk initially 90,914,353,152 B and finally 88,748,888,064 B. Peak RSS 3,387,504 KiB; measured Python process elapsed 21.48 s (includes model loading/download, not environment installation). No compression or paid inference required. Raw model outputs, token IDs and resource logs are synthetic/public only; weights and environments are not retained.

Disposition: CPU execution feasible on this runner, H1 not supported by this prompt/model/fixture set. H2/H3 untested. Next controlled slice: decompose the decision into a deterministic caller/requirement packet and compare balanced decision formulation against raw baseline; test another model and exact same-weight assembly/llama.cpp separately. No review authority.
