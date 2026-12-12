# Stage A v3 pilot — Qwen2.5-1.5B codec-fidelity comparison

Issue: #51
GitHub Actions run: 49035825448
Source main SHA: 0214f02b4bbb841a400621a3b238285b6cc4abc5
Model: Qwen/Qwen2.5-1.5B-Instruct
Resolved model revision: 989aa7980e4cf806f80c7fef2b1adb7bc71aa306
Route: Hugging Face model download -> local Transformers CPU inference on GitHub-hosted runner.

## Question

Does a larger frozen model improve compact-channel decoding under the same Stage A task, seeds and 32-byte model-capsule budget?

Stage A v3 preregistered a second metric before this run:

- original recovery: exact recovery of the original private mapping;
- codec fidelity: for positional oracle arms, exact decoding of the values actually present in the transported payload, regardless of whether that payload was correct or deliberately corrupted.

## Protocol

Four deterministic seeds (101, 202, 303, 404), one 32-byte model-capsule budget, six isolated Agent B arms. No conversation state or cross-call KV state was shared.

## Qwen2.5-1.5B result

| Arm | Trials | Original mean / 4 | Original perfect | Original target | Codec mean / 4 | Codec perfect |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| no channel | 4 | 0.00 | 0 | 0 | n/a | n/a |
| full text | 4 | 4.00 | 4 | 4 | n/a | n/a |
| oracle compact (27 B) | 4 | 2.25 | 2 | 3 | 2.25 | 2 |
| corrupted oracle (27 B) | 4 | 0.00 | 0 | 0 | 1.00 | 1 |
| model capsule (32 B) | 4 | 1.00 | 0 | 4 | n/a | n/a |
| corrupted model capsule | 4 | 0.00 | 0 | 0 | n/a | n/a |

FACT: full-text and no-channel controls remained clean.

FACT: the correct 27-byte oracle was fully decoded in 2/4 trials and recovered the original TARGET in 3/4. The aggregate exact-field score was 2.25/4.

FACT: the deliberately corrupted 27-byte oracle recovered no original fields, as intended, while codec fidelity was 1.00/4 on average with one 4/4 codec-perfect trial. This confirms that codec fidelity and original truth are distinct measurements.

FACT: every 32-byte model-generated capsule contained the complete TARGET value near the start of the payload, and Agent B recovered TARGET in all four trials. The remaining fields were truncated; no trial recovered the full mapping.

## Matched 0.5B comparison

The preceding Stage A v2 run used the same four seeds, the same 32-byte model-capsule budget and the same Agent prompts. Stage A v3 added measurement only; it did not alter the compact grammar or transfer payloads.

| Metric | Qwen2.5-0.5B | Qwen2.5-1.5B |
| --- | ---: | ---: |
| oracle original mean / 4 | 0.25 | 2.25 |
| oracle perfect trials | 0 / 4 | 2 / 4 |
| oracle original target recovered | 0 / 4 | 3 / 4 |
| 32-byte model-capsule original mean / 4 | 0.00 | 1.00 |
| 32-byte model-capsule target recovered | 0 / 4 | 4 / 4 |
| full-text perfect | 4 / 4 | 4 / 4 |
| no-channel original recovery | 0 / 4 | 0 / 4 |

INFERENCE: under this small matched calibration, model scale materially affects both compact-codec use and what Agent A chooses to place early in a constrained capsule. This supports the earlier concern that the 0.5B model was an inadequate semantic-codec organism, not a conclusion that 27–32 bytes are intrinsically insufficient.

This is still only four deterministic seeds and one model family. It is not evidence for historical DeepSeek cross-chat communication, shared KV, or latent semantic transfer.

DISPOSITION: `MODEL_SCALE_EFFECT_OBSERVED / CODEC_FIDELITY_PARTIAL / LATENT_NOT_TESTED`.

## Resources

- 28 model generation calls.
- 4,313 input tokens and 661 generated tokens.
- 184.76 s summed generation wall time; `/usr/bin/time` total elapsed 213.54 s.
- Peak RSS: 9,718,336 KiB (~9.27 GiB).
- Exit status 0.
- The standard 16-GB GitHub-hosted CPU runner completed the 1.5B float32 model without OOM.
- Model weights, Hugging Face cache and virtualenv remained ephemeral on the runner.

## Next mechanistic checkpoint

Stage A has now established a usable explicit-channel/control surface and a model-scale effect. The next distinct experiment should stop conflating text transport with hidden state: implement a shared-KV positive-control arm on an open-weight model, record exact cache tensor shape/bytes and compare it with no-channel/full-text controls. Shared KV is expected to be high-bandwidth and is not itself evidence of a compressed latent language; its purpose is to establish that the laboratory can transfer internal model state observably before attempting learned or compressed latent adapters.
