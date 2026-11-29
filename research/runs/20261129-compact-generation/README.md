# Matched-card actual Qwen generation

Preregistered Model Usage Lab #25 comment 7260836440; DW #97 comment 7260852506. Hosted run 46297802563 SUCCESS at exact source 7929888e774bed057713a857ceb376cf1b7b3cb2. Artifact ZIP verified against GitHub metadata. Serializer copied verbatim from DW 9426296d1f5d8f11d2e98e8cbaef9d3f36cda254 (SHA256 b73cb467600911f2af6d3262350f4e3c9dfe2c0cafae5645e61760554e9f84b9).

Pinned Qwen2.5-0.5B-Instruct 7ae557604adf67be50417f59c2c2f167def9a775, original safetensors, CPU FP32, four threads, seed 7, greedy generation max 12 new tokens, no forced labels or retries. Twelve synthetic matched card pairs, four types of questions, balanced option labels, counterbalanced format order. No real corpus or private data. Actual generation with chat template; all emitted IDs including end-of-sequence counted. Whitespace-normalized exact single-letter scoring, not a free-text diagnosis or proof of reasoning.

| Format | Correct | Valid | Input tokens | Output tokens | Sum generation seconds |
|---|---:|---:|---:|---:|---:|
| Verbose | 4/12 | 12/12 | 6510 | 24 | 20.5248 |
| Compact | 5/12 | 12/12 | 4911 | 24 | 14.7417 |

Input reduction 24.56%; total input+output reduction 24.47%; observed summed generation wall time reduction 28.18%. Compact wins 2, loses 1, ties 9. Random-choice expectation 4/12; no strong accuracy conclusion. Verbose outputs {'X': 7, 'Y': 5}; compact outputs {'X': 11, 'Y': 1}; neither emits Z. This is a small designed fixture; no noninferiority claim, statistical significance or production model qualification. Wall-time comparison is one run on a shared CPU, not SLA or billing. Total runner process measured 43.18 s, peak RSS 3363044 KiB.

Independent replay: python3 -B research/compact-generation/verify.py receipt.json, compare with summary.json. For exact token verification download tokenizer.json and tokenizer_config.json from the pinned HF revision into an ephemeral directory; install tokenizers==0.22.2 and jinja2==3.1.6, run verify_tokens.py receipt.json directory. Verified all 24 full input ID sequences, all 24 decoded final outputs, counts, model file identities and result totals independently on exe.dev without weights. Archive checksums pin exact receipt files; this does not independently reproduce model forward computation. No paid inference or runtime changes. Next use a stronger free model or 1.5B open weights on the same frozen fixtures to separate weak baseline from format effects.
