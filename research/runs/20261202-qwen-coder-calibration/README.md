# Qwen family matched CPU calibration (#34)

Prospective comparison on the same six already-inspected numerical variants and exact typed instruction, unchanged strict validator. 36 planned attempts: general Qwen2.5 0.5B, Qwen2.5-Coder 0.5B and 1.5B, two decoding profiles each. Nine GitHub-hosted shards, no paid API or credentials. All weights are official Qwen Q4_K_M GGUF, pinned revisions and SHA-256 in workflow. Same llama.cpp b12849, cap 768, seed42, CPU runtime and no-tool relay as prior CPU calibration.

Greedy wire byte-identical to prior typed CPU arm; author profile uses temperature .7, top_p .8, top_k 20, repeat_penalty 1.05 for Coder 0.5B and 1.1 otherwise; min_p=0 to avoid adding min-p filtering. Pinned upstream generation_config sources:

- https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/blob/7ae557604adf67be50417f59c2c2f167def9a775/generation_config.json
- https://huggingface.co/Qwen/Qwen2.5-Coder-0.5B-Instruct/blob/ea3f2471cf1b1f0db85067f1ef93848e38e88c25/generation_config.json
- https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct/blob/2e1fd397ee46e1388853d2af2c993145b0f1098a/generation_config.json

This is an approximation to author sampling in llama.cpp, not identical Transformers decoding. Server defaults and rendered prompts from the non-inference apply-template endpoint retained; requested controls and wire hashes verified. One sample per cell; not a statistical estimate, not held-out. Model-specific author profile comparison changes decoding as well as weights; separate from common greedy comparison. No assumption of identical template or tokenizer. No raw SSE archived in this CPU relay; structural acceptance and semantic adjudication distinct.

Same bounded hosted pattern as prior CPU study, first run attempt only, no retries. Each row recorded before proceeding, aggregate replay with missing slots explicit. No claim of production readiness or real-PR benchmark completion.
