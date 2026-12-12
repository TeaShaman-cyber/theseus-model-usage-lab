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

Each seeded trial generates a new synthetic private protocol containing four unpredictable values. Agent A sees the full mapping. Agent B is always invoked with a fresh conversation state. Four arms are compared:

1. `no_channel` — no private payload;
2. `full_text` — complete mapping, positive control;
3. `capsule` — Agent A output truncated to a fixed UTF-8 byte budget;
4. `corrupted_capsule` — deterministic corruption of the same capsule with the **same byte length**.

The public protocol ID is visible to Agent B; the target and three private signal values are not present in the no-channel query. Exact key/value scoring avoids semantic-judge leakage.

This first checkpoint tests measurement integrity and whether a tiny frozen model can use a compact explicit capsule. It does **not** test latent communication or historical DeepSeek backend behavior.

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
