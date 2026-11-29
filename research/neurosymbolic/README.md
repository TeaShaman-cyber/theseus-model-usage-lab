# Constrained neuro-symbolic decision pilot (#25)

Protocol: https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/25#issuecomment-7257212722

Model Qwen2.5-0.5B-Instruct (pinned revision), CPU only, same forward pass for both arms. 27 synthetic cases from three narratives, nine hand-labelled truth patterns. The model sees complete textual evidence, but not the gold label or certification metadata. Rule layer receives only a partial certified assignment, enumerates possible decisions using strong Kleene logic, and masks impossible choices. No fitting, no extra model call. Compare against neural-only and symbolic-only (unresolved explicitly recorded), retain all rows and raw three-candidate logits. This is a deliberately small mechanical transfer of NeSyS's principle, not the NeSyS algorithm, a general benchmark, a blinded evaluation, or a claim of superiority over a larger model. Gold is defined by the known policy, so zero hybrid regressions are a mathematical consequence of correct certified inputs, not an empirical claim of semantic reliability. Later experiments must measure extraction/certification errors and open-ended tasks.

Local contract: python3 -B -m unittest discover -s research/neurosymbolic -p 'test_*.py'
The CPU job runs only on the exact research branch when experiment files change; no model cache or weights uploaded. Receipt includes exact weight and tokenizer hashes, source SHA, fixture hash and model scores. Replay with python3 -B research/neurosymbolic/verify.py receipt.json.

## Second run: partial evidence
Preregistered in #25 comment 7257308900. Six truth patterns, three narratives,
all six label permutations: 108 forward passes, 18 underlying cases. Exactly
two answers remain possible on every sound mask. Only ALLOW/DEFER and
DENIED/DEFER pairs occur; each pair has three truth patterns. Gold labels and
positions balanced. Compare fixed label preference (ALLOW, DEFER, DENIED),
first admissible position, and uniform random expected accuracy (50%).
Stress replay replaces one certified value at a time with either other value;
this is an artificial corruption census, not an observed extraction error rate.
No new model calls for stress. V1 remains replayable from its original receipt.
