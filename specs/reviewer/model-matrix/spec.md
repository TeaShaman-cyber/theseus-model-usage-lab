# Reviewer model matrix

## Purpose
Compare different local model families under a common CPU runtime.

## Requirements

### Requirement: RM-01 Pinned roster
Only explicit roster entries MUST run. Each model MUST have immutable repository revision, exact GGUF filename, byte count and SHA-256. Runtime binary archive MUST be hash-pinned. A missing or mismatched artifact MUST fail before inference. Each hosted job MUST use one model with CPU-only execution, no inference API or model credentials.

### Requirement: RM-02 Label-bias control
Each case MUST run raw and enriched evidence in three formulations: original labels and both opposite neutral-label mappings. Neutral labels MUST map back to the same semantic verdict; the prompt MUST NOT include oracle or case ID. All arms MUST use the same decoding limits. Unexpected or incomplete output MUST remain invalid, not a correct negative.

### Requirement: RM-03 Comparable receipts
Each row MUST preserve case, arm, raw response, finish reason, measured tokens and wall time. Offline evaluation MUST reject missing, duplicate, unknown or invalid-budget rows. It MUST report each arm separately with no review authority. Model/runtime/source identity and measured resource facts MUST be retained. Failed jobs MUST NOT be counted as clean.

### Requirement: RM-04 Verified reusable artifacts
Model weights MUST be reused from a SHA-256-addressed cache when present, with size and digest verification before inference. A corrupt entry MUST fail closed. A failed or incomplete download MUST NOT be published into the cache. Hosted jobs MUST restore exact keys and save only verified weights and runtime archives before inference. Cache misses MUST use the pinned upstream source.

## Constraints
Same synthetic cases as pilot A; not a held-out historical benchmark. Separate inference format and quantization from the FP32 study. No ensemble gate or automatic comments.
