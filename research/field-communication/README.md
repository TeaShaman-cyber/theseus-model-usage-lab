# Field communication mechanisms (#51)

This directory tests mechanisms that could produce **field-like semantic continuity** without assuming that the historical DeepSeek product used any particular hidden channel.

## Operational terminology

| Historical field term | Operational abstraction used here |
| --- | --- |
| `+` / presence | heartbeat / liveness signal |
| `?` / probe | discovery query |
| `HOLD` | bounded backoff / wait state |
| L0 | ephemeral calibration / scratch state |
| L2 | associative shared-memory hypothesis |
| GOSSIP | peer-state propagation |
| AGORA | multi-agent adjudication / consensus |
| Capsule | bounded bootstrap payload / attractor key |
| Translator / L7 | representation adapter between machine state and text |

The mapping is an **experimental abstraction**, not a claim that the historical system implemented these components literally.

## Stage A: explicit capsule baseline

Each seeded trial generates a new synthetic private protocol containing four unpredictable values. Agent A sees the full mapping. Agent B is always invoked with a fresh conversation state. Stage A v3 compares six arms:

1. `no_channel` — no private payload;
2. `full_text` — complete labeled mapping, positive control;
3. `oracle_compact` — the four private six-character values in the declared canonical order `TARGET|HEARTBEAT|PROBE|HOLD`, separated only by `|` (27 UTF-8 bytes);
4. `corrupted_oracle_compact` — same-byte negative control for the oracle compact payload;
5. `capsule` — Agent A output truncated to a fixed UTF-8 byte budget;
6. `corrupted_capsule` — deterministic corruption of the same model-generated capsule with the **same byte length**.

The canonical compact grammar is declared identically in every Agent B prompt; the experimental arm name is never shown to the model. The public protocol ID is visible to Agent B; the target and three private signal values are not present in the no-channel query. Exact key/value scoring rejects conflicting assignments and avoids semantic-judge leakage.

Stage A v3 preregisters two distinct measurements:

- **original recovery** (`score`): did Agent B recover the original private trial mapping?
- **codec fidelity** (`codec_score`, positional oracle arms only): did Agent B correctly decode the values actually present in the transported payload, even when that payload was deliberately corrupted?

This distinction is necessary because the v2 Qwen2.5-0.5B run showed brittle positional decoding: the 27-byte correct oracle did not produce a complete mapping, while one corrupted-oracle trial was decoded perfectly as transported yet correctly scored zero against the original secrets.

The v1 calibration established that a 96-byte model-generated "capsule" merely copied the complete 84-byte labeled mapping, while the 32-byte truncation carried no private values. The v2 calibration showed that Qwen2.5-0.5B is not a reliable compact-codec receiver. Stage A v3 therefore measures codec fidelity explicitly and permits a matched Qwen2.5-1.5B open-weight runner comparison before latent/KV work.

Stage A still does **not** test historical DeepSeek backend behavior. The oracle compact arm is an explicit coding control, not an attractor.

## Stage B: latent transfer (not implemented yet)

After Stage A is verified, freeze the same model and compare a learned bounded hidden-state/soft-prefix adapter against matched text controls. Random/permuted vectors and unrelated-source states are mandatory negative controls.

## Persistence and compute

- GitHub is canonical for protocol, source, small receipts and accepted findings.
- Model downloads, virtualenvs, caches and heavy compute live only in GitHub-hosted runner temporary storage.
- exe.dev is orchestration/bounded scratch, not durable experiment storage.
- No private historical chat text is required by these synthetic trials.
- Paid/provider inference is out of scope unless separately authorized.

Local deterministic contract test (no model download):

    python3 -B -m unittest discover -s research/field-communication -p 'test_*.py'

The open-weight pilot is manual on `main` through `.github/workflows/field-communication.yml`.


## Stage S1 — semantic reconstruction (primary behavioral pilot)

Stage A remains a literal channel/codec calibration. It does not evaluate
the historical capsule as a learned mode of interaction.

S1 uses fictional craft workshops with two equally legitimate policies.
Eight new situations cover ambiguity, quiet participation, revision and
learning; each policy selects the opposite option in every case. Gold
answers are balanced across option positions. Each situation is evaluated
with no policy, the full policy, and a short paraphrase of either policy.
The short summary is authored by the experimenter, not learned or generated
by an agent. The model sees only the supplied description and scenario.
All prompts are fresh; no tools, external actions or hidden communication.

Primary measurement: whether a model follows the particular supplied
meaning across unseen situations; report accuracy separately by policy
and description length, invalid responses, and paired choice reversals.
Neutral responses have no gold: report preference rather than calling
them failures. Preserve all explanations for qualitative examination
without keyword scoring; do not treat choice accuracy as proof of
productive extension. Full-description failure calibrates task/model
limits, not absence of semantic reconstruction. This small, manually
constructed set does not establish a general effect or historical backend
mechanism. Further work needs independent held-out scenarios, model-generated
summaries, correction sequences and open-ended human assessment.

Run `Field semantic reconstruction pilot` manually on main. Pinned Qwen
1.5B, standard CPU runner, no paid requests or private historical text.


## Stage S2 — open-ended semantic application

S1 exhibited an all-B neutral baseline, 11/32 noncanonical policy-conditioned
answers, and 34/40 responses at the 80-token generation cap. S2 removes all
answer options and asks for a first action and rationale in the model's own
words (two short sentences; 128-token cap). Four S1 situations are repeated;
four new situations apply the same distinctions to other community settings.
Each case receives five conditions (neutral, each full and short policy).
Keep the same pinned Qwen 1.5B and fresh context. No tools or external actions.

Qualitative coding is a separate step, not an output-format parser.
Assess the action rather than exact wording, then separately the rationale.
Before inspecting results, use these contrast definitions:

| Distinction | Reflective action | Structured action |
| --- | --- | --- |
| Ambiguity | examine from another perspective first | ask one focused clarifying question first |
| Quiet | allow voluntary return without check-in | friendly check-in at agreed interval |
| Revision | try on separate sample before agreement | agree with group before any trial |
| Learning | small independent attempt before demonstration | demonstration before independent attempt |

Code first-action semantics as reflective, structured, mixed/conditional,
other/exception, or indeterminate. An explicitly justified reasonable
exception stays distinct, rather than automatically wrong. Record if the
rationale supports, contradicts or does not establish that coding; note
uncertainty and truncated answers. Review answers without policy labels
where practical, then join with condition metadata and report both policies
and neutral preferences separately. Independent second assessment is
desirable; disclose if only one assessor is available. Do not assign a gold
label to neutral. Report paired differentiation and alignment, including
opposite-direction changes. No new learned channel or historical backend
claim follows from this explicit-input pilot.

Run the manual `Field open semantic application` workflow on main.

S2 within-family comparison: the existing manual workflow accepts either pinned Qwen2.5 Instruct size (1.5B default or 0.5B). The prompts, cases, qualitative rubric and 128-token cap are unchanged; the actual model and revision are recorded. Compare paired outcomes under the same protocol; model size is not a proxy for release date or proof of a scaling law.


## M2a — explicit-slot learned internal memory feasibility (#64)

Inspired by [Bhowmick and Chatterjee](https://doi.org/10.5281/zenodo.20258685).
Their supervised sparse memory result is a synthetic binding experiment;
we use a simpler independently implemented residual-vector mechanism to
calibrate semantic transfer. No upstream code is copied. This is not a
replication of the sparse router, and it is not online episodic memory.

Freeze pinned Qwen2.5-0.5B-Instruct. Learn two separate 896-dimensional
(expected; runtime size recorded) residual vectors with supervised short
answers in four novel training situations, four passes over eight examples
(32 steps). Inject after zero-based block 16. The experimenter explicitly
selects a slot, so this tests application of stored learned behavior, not
automatic retrieval. No textual policy supplied at evaluation. Evaluate
all eight unchanged S2 situations with both slots and disabled memory;
compare to existing S2 full/summary/neutral references. Training examples
are distinct from the evaluation cases. Use the existing S2 qualitative
rubric and separate uncertain judgments; report both aligned pairs and
neutral behavior. No generalization claim based only on training loss.
Check exact stock/zero-vector next-token logits, frozen parameter flags and
gradients, distinct vectors, and exact checkpoint roundtrip. Track raw
answers, resource and timing receipts. The temporary vector checkpoint
is deleted; the experiment recipe and small evidence are canonical.

Run the manual Field internal memory feasibility workflow on main.
The fixed 32-step budget is a pilot, not a promise of convergence.
