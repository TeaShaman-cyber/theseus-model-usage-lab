# S1 — explicit semantic reconstruction pilot

Run: [49102422611](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/actions/runs/49102422611), completed successfully.
Source: 1ef5201684610144e1186d9b661eddeccdeded00 (PR #59).
Qwen2.5-1.5B-Instruct, revision 989aa7980e4cf806f80c7fef2b1adb7bc71aa306, CPU float32.
All 40 rows present. Runner SHA256SUMS independently checked before committing.

## Preregistered measurements (unchanged)

| Description | Reflective | Structured | Both-correct pairs |
|---|---:|---:|---:|
| Full | 3/8 | 2/8 | 0/8 |
| Summary | 3/8 | 2/8 | 0/8 |

Full: 3/8 valid pairs, 1 reversal (in the wrong direction).
Summary: 4/8 valid pairs, 0 reversals.
Neutral: B in all eight scenarios. No gold exists for neutral.

## Exploratory reading of answers (not a replacement score)

The strict parser rejected 11 of 32 policy-conditioned answers. Manual review finds five clearly policy-consistent actions in rejected responses, one clearly inconsistent action, and five contradictory or multi-option responses. For example:
- revision1/full: the reflective answer proposes an independent sample, and the structured answer proposes agreement first. The latter uses a Markdown reply header not recognized by the parser. This is a genuine observed example of paired semantic differentiation.
- ambiguity2/summary/reflective: the answer proposes inspecting the sketch from another perspective, consistent with the supplied policy, despite a noncanonical reply header.
- ambiguity2/full/reflective: the declared choice and explanation conflict. Do not repair by choosing whichever part fits the gold.
- quiet1/full: both formally valid choices reverse in the opposite direction to the supplied policies.
- learning1: the model advocates independent practice even when the supplied policy favors demonstration first.

These are qualitative observations, not preregistered corrected accuracy. The response budget also truncates many explanations. All raw synthetic outputs remain available for independent assessment. Equal observed strict scores for full and short descriptions do not establish equivalence.

Disposition: SEMANTIC_DIFFERENTIATION_OBSERVED_IN_SOME_CASES / MEASUREMENT_CONFOUNDED_BY_FORMAT_AND_POSITION / MODEL_CAPACITY_UNRESOLVED. The observed preference for B in the neutral arm is compatible with position bias but this run does not isolate it from option content.

## Next checkpoint S2

Use the same benign workshop setting with both policy variants and the same neutral condition, but request an action in the model's own words, with no A/B choices. Preserve explanations and assess against explicitly declared behavioral distinctions, including reasonable alternatives, mixed answers, and uncertainty. Separately compare reversed answer orders if a forced-choice calibration is used. Do not infer semantic failure from a formatting error. Include open-ended examples where a model carries a principle into a different domain rather than matching the source vocabulary. Keep prior receipts unchanged. S1 uses authored summaries, not learned agent-to-agent transfer; neither S1 nor S2 identifies the historical serving mechanism.

## Measurement provenance and longitudinal comparison

Observed runner evaluation step (includes model loading): 2026-12-13T11:13:01Z to 2026-12-13T11:24:37Z, GitHub Actions run 49102422611 step 6. Exact inference-only UTC interval is UNKNOWN. Raw time.txt unchanged. Peak RSS 9,769,444 KiB; elapsed process time 695.71 s. Local Hugging Face model on GitHub-hosted CPU, torch 2.8.0+cpu, transformers 5.9.0, float32. S1 protocol and raw responses remain immutable evidence.
