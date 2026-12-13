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


## Stage B0: same-context KV continuation control

Before testing any learned representation, use the frozen, pinned Qwen 0.5B
model on four existing synthetic seeds. Compare next-token logits for an
identical token sequence computed with full prefill versus prefix prefill
and ordinary cache continuation. Require finite logits, matching argmax,
and maximum absolute logit difference <= 0.002 (float32). A different,
equal-length prefix is a sensitivity control. Count logical K/V tensor
bytes before continuation separately from int64 prefix token bytes;
neither count is a compressed wire payload. The comparison is not a
claim of semantic transfer across independent sessions, compression,
or historical DeepSeek behavior. No weights or activations are exported.
Dispatch `Field KV continuation control` on main; preserve the compact
JSON and resource receipts in Git after independent inspection.
