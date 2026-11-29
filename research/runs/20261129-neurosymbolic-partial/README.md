# Counterbalanced partial-evidence pilot: Qwen 0.5B

Protocol: issue #25 comment 7257308900; exact executed SHA 3502c7dcb76a99cac9729e373cfa00d608cac4f4.
Run https://github.com/TeaShaman-cyber/theseus-model-usage-lab/actions/runs/46272998549, completed success.
Artifact ID 15314379996, GitHub-reported archive SHA256 b6f500e3b684da8b05ee54433d2bb599a056d4db397df4a2f78d23fb0b29b718.
Pinned Qwen2.5-0.5B-Instruct revision 7ae557604adf67be50417f59c2c2f167def9a775; every downloaded model/tokenizer file hash matches first pilot. Torch 2.8.0+cpu, transformers 5.9.0, huggingface-hub 1.33.0. CPU FP32, seed 7. Process 61.49 seconds, peak RSS 3372108 KiB. No external model inference calls.

18 synthetic underlying cases (six patterns in three narratives), all six answer-order permutations (108 actual forward passes). All gold labels and positions equally represented. Each sound certification leaves exactly two possible decisions. Two feasible mask families, ALLOW/DEFER and DEFER/DENIED. Independent oracle replay and byte comparison of summary passed after artifact download.

Neural 42/108, hybrid 55/108; 13 wins, 0 losses (zero losses follows from sound masking). Random-within-mask expected 54/108, fixed predeclared label preference and first allowed position each 54/108. Symbolic-only resolves none. On 31 cases where model top choice excluded, reranked output correct in 13. Neither neural nor hybrid got all six permutations right on any of the 18 underlying cases. Posthoc best constant choice for each mask family would score 72/108 (not preregistered and not a generalizable estimate). No meaningful evidence of synergy above simple guessing in this pilot. No i.i.d. inference from 108 correlated presentations.

Stress replay: all 360 single-certified-value substitutions, 126 excluded the true answer, 143 yielded correct hybrid decision, 85 changed a previously correct sound hybrid decision to incorrect. This is a synthetic corruption census with unequal number of variants per case, not estimated real extraction error probability. The factual certification boundary matters more than scoring sophistication. Do not promote hard masks on unverified extracted premises.

Disposition: KEEP experiment/measurement method; reject claim that these observations demonstrate synergy for Qwen 0.5B; PARK production integration. Next compare a stronger model under the same frozen protocol, with a certification/extraction evaluation separate from the oracle mask. This is constrained next-token choice, not open-ended hypothesis generation. Narrative cases share one rule; no model-wide conclusion.

Replay: python3 -B research/neurosymbolic/verify_partial.py research/runs/20261129-neurosymbolic-partial/receipt.json
