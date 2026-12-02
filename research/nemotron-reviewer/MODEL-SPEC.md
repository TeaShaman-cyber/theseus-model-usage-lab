# Nemotron 3.5 Lightning reviewer research (#32)

2026-12-02. Independent research branch based on `a063299f341eb27c588849e69544108cd0ef96a0` (#30). Do not overwrite or implicitly reinterpret the DeepSeek model specification or previous NIM pilot. This is a research note, not production policy or spend authorization.

## Documented model and API behavior

- NVIDIA model card (NVFP4 checkpoint) describes 30B total / 3B active, hybrid Mamba/MoE/attention, context up to 1M in validated serving setups, temperature 1.0 and top_p 0.95. Hosted API exact checkpoint, server configuration, effective maximum context/output and cache implementation are UNKNOWN; a checkpoint card does not prove deployment identity.
- Model-specific reasoning control is `chat_template_kwargs.enable_thinking`. NVIDIA's NIM 2.0.10 guide documents a separate `thinking_token_budget` for Chat Completions, distinct from total `max_tokens`; support on the hosted endpoint is not yet verified. Do not equate the local DSH `low` label with a Nemotron effort or token allocation.
- Ordinary multi-turn Chat Completions resend conversation messages; the guide recommends retaining assistant content rather than feeding parsed reasoning back. Whether and how tool-enabled histories are handled by the hosted endpoint is a separate open question. Never apply this policy to DeepSeek's tool-enabled history.
- The NVIDIA card describes `nemotron_v3` reasoning and `qwen3_coder` tool parsers; it recommends `force_nonempty_content` for coding agents. These are candidate profile-specific controls, not evidence that the remote deployment implements them. No tool-enabled workflow is tested in this study.
- The guide recommends JSON mode for schema-validated structured output and warns that it may suppress visible reasoning. Test `response_format: {type: json_object}` separately, retaining the existing thinking flag, sampling, output limit and response clocks. Do not conflate JSON syntax with semantic correctness, or a missing visible reasoning field with zero internal reasoning.
- NVIDIA's reported coding/training benchmarks are not independent review-quality results. No extrapolation to Codex parity or model/provider equivalence.

## Boundary and common evidence

Reuse the existing transport, stream terminal checks, exact final-byte custody, independent synthetic fixture scoring and explicit UNKNOWN outcomes. These mechanisms do not assume particular model reasoning semantics. Cross-model benefit is a hypothesis; per-model verification remains required. Keep provider routing, reasoning controls, context profiles, tool/history translation and prompt calibrations separate. Keep raw captures private. Do not generalize a passing no-tool packet into autonomous repository review or production QA.

Existing DeepSeek source and NIM baseline are untouched. The only candidate implementation in this branch is a no-tool JSON mode variant of the existing Lightning packet handler. Prior #30 run archive remains immutable. No new infrastructure or fallback route.

## Sources read on 2026-12-02

- NVIDIA [model card](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-NVFP4), API Client / Tool Calling / deployment context. The source is a model card, not proof of the hosted endpoint implementation.
- NVIDIA [NIM for LLM 2.0.10 model-specific guide](https://docs.nvidia.com/nim/large-language-models/2.0.10/get-started/advanced/get-started-nemotron-3.5-lightning), Known Issues / Multi-Turn / Thinking Budget / Structured JSON Output. Version 2.1.6 exact page was unavailable during retrieval; latest hosted runtime version UNKNOWN.
- [Hosted model catalog](https://build.nvidia.com/nvidia/nemotron-3.5-lightning-30b-a3b). Prior live baseline at `research/runs/20261202-nim-transport/README.md` in the pinned #30 branch.

## Hosted observations added 2026-12-02

Later experiments supersede the initial unknowns above: fixed ordinary history and one constant arithmetic tool round completed both directly and in DSH (see research/runs/20261202-nemotron-native-fixture-live). These are bounded interoperability results, not full repository-review capability. The full receipt-verifier quality calibration (research/runs/20261202-nemotron-quality-pair) observed the documented `thinking_token_budget` parameter on hosted Lightning: with max_tokens 16000 and thinking_token_budget 12000, both calls stopped with 11999 reported reasoning tokens and visible answers. Without an explicit split, 8192 (both cases) and 16000 (original only) ended length without final content. Both split-budget answers were JSON but failed the existing review shape. Thus hosted budget support is observed for these calls; general effectiveness/limits remain unknown. Keep generation controls per model, preserve strict quality and completion independently, and compare plain numbered source representation next. No permanent budget defaults changed.

## Hosted generation ceiling and unconstrained-reasoning calibration (2026-12-02)

The hosted [Lightning API reference](https://build.nvidia.com/nvidia/nemotron-3.5-lightning-30b-a3b/apireference), distinct from local-serving examples, specifies max_tokens maximum 32768/default 16384 and reasoning_budget=-1 to disable separate reasoning-budget enforcement (default 16384). Use the provider's documented ceiling, not a small synthetic-pilot cap, when studying natural completion. With exact frozen provider messages and these controls, one call stopped at 30453 reasoning / 30833 total generated tokens, and the repaired control exhausted all 32768 generated tokens in reasoning. Both complete SSE captures exceeded 2 MiB; existing 32 MiB capture envelope was used for parsing as well. See research/runs/20261202-nemotron-hosted-full-generation. One completed but invalid review, one incomplete; no generalized quality conclusion. The earlier smaller-limit and forced-budget runs are historical calibration, not evidence of natural completion or a preferred default. Separate generation, transport and semantic acceptance; do not reduce reasoning merely to optimize token ratios.
