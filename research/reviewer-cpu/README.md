# CPU reviewer research (#28)

Goal: reduce dependency on quota-limited external LLM review without weakening deterministic QA. No production reviewer or merge authority.

## Evidence and predecessors

- [Model Usage #25 / #27](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/pull/27): actual compact-evidence Qwen CPU generation. Reported by that PR: 24 generations, 24.56% fewer input tokens, 28.18% lower observed generation time, 4/12 vs 5/12 correct; PR remains a separate candidate, not accepted evidence of quality gain.
- [Dreaming Worker #97](https://github.com/TeaShaman-cyber/theseus-dreaming-worker/issues/97): compact evidence and bounded model routing.
- [Repo Search #102](https://github.com/TeaShaman-cyber/theseus-repo-search-lab/issues/102): Poincare runner Btrfs probe, exact run 46122654136 / job 140910309325, artifact 15255030614. Byte comparison and 20-module continuation passed; physical image 5,616,414,720 B vs 53,126,063,837 logical B before continuation. Compression is a measured option for disk pressure, not an assumption for small model weights.
- [Repo Search #246](https://github.com/TeaShaman-cyber/theseus-repo-search-lab/issues/246) / [#272](https://github.com/TeaShaman-cyber/theseus-repo-search-lab/issues/272): CRAP and same-coverage Sonar.
- [Session Search](https://github.com/TeaShaman-cyber/theseus-session-search-lab): historical review corpus candidate. Freeze exact pre-fix commits, confirmed findings and independent regression witnesses before evaluating real PR recall.
- [llm.asm](https://github.com/alesha-pro/llm.asm) and [llama.cpp](https://github.com/ggml-org/llama.cpp): separate runtime experiment; match weights, quantization and tokenization before comparing speed. Do not infer nested virtualization support.

## Pilot A

Three synthetic paired changes, each with identical raw diff and different direct-caller requirement. Expected labels are independent of prompt construction:
- sign: input -2 must remain -2 for signed output or become 2 for magnitude;
- index: input 3 must remain 3 for count or become 2 for last zero-based index;
- order: input [2,1] must retain order or become [1,2] for sorted output.

These are synthetic oracle witnesses, not real PR defects. Static AST extracts direct caller source without oracle access. Raw/enriched pair order alternates. Fixed revision, greedy CPU inference, same 1024 input/12 output token limits. Exact output labels only; EOS required. No model credentials or paid inference. Results are descriptive at n=6; neither an improvement claim nor a Codex replacement decision.

Workflow: Local reviewer CPU pilot. Local unit tests: PYTHONPATH=src python -m unittest discover -s tests. Heavy model only in hosted runner, artifact contains actual inputs/outputs and resource receipts. Use exact source and SHA256SUMS when accepting results. Never commit weights or environment caches.

## Pilot B: multiple families, same CPU runtime

Pinned model registry in src/reviewer/matrix.py (HF metadata read with blobs=true, exact file size and LFS sha256). Model source licenses: Qwen2.5-0.5B Apache-2.0; SmolLM2-1.7B Apache-2.0; IBM Granite 3.3 2B Apache-2.0; Microsoft Phi-3 Mini MIT; Microsoft Phi-4 Mini MIT upstream, third-party Bartowski GGUF quantization. LiquidAI LFM2-1.2B is a future candidate after custom-license review. No gated models or credentials. llama.cpp release b12849 pinned archive SHA-256. Each job loads one model on CPU with 4 threads; no external inference API.

Each of six previous synthetic cases is evaluated in six arms (raw/enriched x original/forward/reverse labels), 36 generations per model. Neutral A/B mappings swap the semantics, C remains UNKNOWN. This measures label sensitivity, not an independent held-out benchmark; no claim of equivalence between FP32 Pilot A and Q4 Pilot B. Preserve all outputs and EOS/finish reason; surrounding whitespace normalized for this pilot. Compare false positives, correct negatives and abstentions separately; compare neutral orientations rather than selecting best post hoc. Equal output and context limits are not equal token counts across tokenizers. Peak child RSS is maximum across children, not total job RAM. No consensus or production review authority.
