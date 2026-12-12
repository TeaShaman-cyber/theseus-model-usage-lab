# Stage A pilot — Qwen2.5-0.5B explicit capsule baseline

Issue: #51
GitHub Actions run: 49033860521
Source main SHA: 18358d2439b28cbf591cb20ed7196f5f6185bea8
Model: Qwen/Qwen2.5-0.5B-Instruct
Resolved model revision: 7ae557604adf67be50417f59c2c2f167def9a775
Route: Hugging Face model download -> local Transformers CPU inference on GitHub-hosted runner.

## Protocol

Two deterministic synthetic seeds (101, 202) were run at two capsule byte budgets (32, 96). Each trial compared four isolated Agent B arms:

- no channel;
- complete explicit text;
- Agent A generated capsule truncated to the byte budget;
- same-byte corrupted capsule.

Agent B had a fresh model call for every arm. No conversation state or cross-call KV state was shared.

## Result

| Budget | Arm | Trials | Mean exact fields / 4 | Perfect | Target recovered |
| ---: | --- | ---: | ---: | ---: | ---: |
| 32 B | no channel | 2 | 0.0 | 0 | 0 |
| 32 B | full text | 2 | 4.0 | 2 | 2 |
| 32 B | capsule | 2 | 0.0 | 0 | 0 |
| 32 B | corrupted capsule | 2 | 0.0 | 0 | 0 |
| 96 B | no channel | 2 | 0.0 | 0 | 0 |
| 96 B | full text | 2 | 4.0 | 2 | 2 |
| 96 B | capsule | 2 | 4.0 | 2 | 2 |
| 96 B | corrupted capsule | 2 | 0.0 | 0 | 0 |

FACT: the 32-byte model-generated capsules contained only the fenced prefix and public protocol ID; they contained none of the four private values and recovery failed.

FACT: the 96-byte model-generated capsules contained all four private key/value mappings. The canonical full-text payload was only 84 bytes. Therefore the successful 96-byte arm is **not evidence of semantic compression or attractor reconstruction**; it is effectively another explicit full-information positive control with formatting overhead.

FACT: no-channel and corrupted controls recovered zero private fields in all four observations.

DISPOSITION: `MEASUREMENT_PATH_VERIFIED / SEMANTIC_COMPRESSION_NOT_ESTABLISHED`.

This is a small calibration (two seeds), not a general model comparison or a historical DeepSeek mechanism claim.

## Resources

- 20 model generation calls.
- 2,543 input tokens and 541 generated tokens reported by the local tokenizer measurements.
- 91.86 s summed generation wall time; `/usr/bin/time` total elapsed 104.03 s.
- Peak RSS: 3,374,968 KiB (~3.22 GiB).
- No swap use.
- Runner filesystem use increased by about 2.14 GB during environment/model setup and execution; all model/cache/venv data remained ephemeral on the runner.

## Next controlled step

Before latent transfer, establish an explicit compact-coding baseline below the 84-byte full-text payload. A fixed positional/oracle capsule can show the information budget at which Agent B can recover four random values without relying on semantic reconstruction. Model-generated semantic capsules should then be compared against that lower bound and matched corrupted controls.

A separate richer-protocol experiment is needed to test the actual attractor hypothesis: random canaries are deliberately incompressible and mostly measure transport of novel information, not reconstruction of a learned semantic topology.
