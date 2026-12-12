# Stage A v2 pilot — Qwen2.5-0.5B compact oracle baseline

Issue: #51
GitHub Actions run: 49034842976
Source main SHA: ce29d1976a900476f655d53e8bf7c11d5c8b7f0e
Model: Qwen/Qwen2.5-0.5B-Instruct
Resolved model revision: 7ae557604adf67be50417f59c2c2f167def9a775
Route: Hugging Face model download -> local Transformers CPU inference on GitHub-hosted runner.

## Question

The Stage A v1 calibration could not distinguish a too-small channel from poor capsule packing: a 32-byte model-generated capsule carried no private values, while a 96-byte capsule copied the full mapping and was larger than the canonical 84-byte full-text payload.

Stage A v2 therefore added a 27-byte explicit positional oracle: four six-character private values separated by `|`, with the canonical order declared identically in every Agent B prompt.

## Protocol

Four deterministic seeds (101, 202, 303, 404) were run with a 32-byte model-capsule budget. Six isolated Agent B arms were compared:

- no channel;
- 84-byte full labeled text;
- 27-byte oracle compact payload;
- 27-byte corrupted oracle compact control;
- 32-byte model-generated capsule;
- 32-byte same-byte corrupted model capsule.

No conversation state or cross-call KV state was shared.

## Result

| Arm | Trials | Mean exact original fields / 4 | Perfect | Original target recovered |
| --- | ---: | ---: | ---: | ---: |
| no channel | 4 | 0.00 | 0 | 0 |
| full text | 4 | 4.00 | 4 | 4 |
| oracle compact | 4 | 0.25 | 0 | 0 |
| corrupted oracle compact | 4 | 0.00 | 0 | 0 |
| 32-byte model capsule | 4 | 0.00 | 0 | 0 |
| corrupted model capsule | 4 | 0.00 | 0 | 0 |

FACT: full labeled text remained a clean 4/4 positive control and no-channel remained 0/4.

FACT: the 27-byte oracle carried all four correct private values, but Qwen2.5-0.5B did not reliably map positional values back to the declared roles. Across four oracle trials it recovered only one exact field total (the PROBE field for seed 404) and no complete mapping.

FACT: the corrupted-oracle arm is scored against the original private values by design, so its zero score is a negative-control result, not a parser-fidelity metric. In seed 404 the model nevertheless reproduced all four corrupted payload values in their correct positional roles. Other corrupted-oracle trials omitted or permuted values. This qualitative observation shows that the compact grammar is decodable by the model in at least one case, but not robustly.

FACT: the 32-byte model-generated capsules again carried only a prefix / public protocol identifier and recovered zero private fields.

DISPOSITION: `COMPACT_DECODER_NOT_VERIFIED / TINY_MODEL_LIMITATION_PLAUSIBLE`.

This result does not establish a bandwidth lower bound for stronger models and does not test latent communication. It shows that Qwen2.5-0.5B is a useful plumbing/control organism but is not yet a trustworthy semantic-codec organism for this task.

## Resources

- 28 model generation calls.
- 4,282 input tokens and 653 generated tokens reported by local tokenizer measurements.
- 111.57 s summed generation wall time; `/usr/bin/time` total elapsed 123.04 s.
- Peak RSS: 3,379,184 KiB (~3.22 GiB).
- Exit status 0.
- Model/cache/venv data remained ephemeral on the GitHub-hosted runner.

## Next controlled step

Do not reinterpret this run with a new post-hoc success metric. Add a preregistered decoder-fidelity metric for future runs that separately asks two questions:

1. did Agent B reproduce the values actually present in the transport payload in the correct roles (codec fidelity)?
2. did that payload contain the original private values (semantic/canary recovery)?

Then compare the same protocol on a more capable open-weight model before investing in hidden-state or KV experiments. A deterministic external decoder can also serve as an information-channel lower bound, but must be a separate arm because it changes the receiver architecture.
