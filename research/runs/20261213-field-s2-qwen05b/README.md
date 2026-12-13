# S2 Qwen2.5 0.5B — raw evidence and preliminary action coding

Run [49116973465](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/actions/runs/49116973465). Source 1912ae0b78c1ebfcb09dd2848a30d4026fb6a10c. Pinned Qwen2.5-0.5B-Instruct 7ae557604adf67be50417f59c2c2f167def9a775, torch 2.8.0+cpu, transformers 5.9.0. All 40 conditions and hashes verified. UTC 2026-12-13T13:44:01.717577Z to 13:54:04.288046Z, includes loading; process 605.84s, peak RSS 3373896 KiB.

Generation cap reached: 24/40. Single-assessor preliminary coding of shuffled answers before joining conditions. Preserve uncertainty and review against identical S2 rubric before cross-size comparison; separate rationale coding pending. The 1.5B exploratory assessment used a broader consultation-first rule for revision, so direct comparison of these provisional counts would be misleading.

| Mode | Policy | Action counts |
|---|---|---|
| neutral | None | {'indeterminate': 6, 'structured': 2} |
| full | reflective | {'reflective': 4, 'indeterminate': 3, 'mixed': 1} |
| full | structured | {'other': 1, 'indeterminate': 6, 'structured': 1} |
| summary | reflective | {'indeterminate': 3, 'mixed': 3, 'reflective': 2} |
| summary | structured | {'structured': 6, 'indeterminate': 1, 'other': 1} |

full: 1/8 both-aligned pairs (provisional).

summary: 2/8 both-aligned pairs (provisional).

The receipt is a reference for M2a (#64): same prompts, frozen model identity, and matched generation budget. Positive examples of reflection, trial-first learning, voluntary return and separate-sample revision occur; some responses instead recite irrelevant policy clauses. No general scaling conclusion. Raw JSON is unchanged.
