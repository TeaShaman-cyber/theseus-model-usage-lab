# CPU reviewer pilot

## Purpose
Run a bounded matched synthetic experiment on an open-weight model.

## Requirements

### Requirement: CP-01 Matched evidence generation
A synthetic pair MUST contain an identical raw diff with different direct caller context and opposite independently specified oracle labels. Enrichment MUST use static AST direct calls and MUST NOT read the oracle. Missing or ambiguous target/caller MUST fail closed. Every case MUST be identified uniquely.

### Requirement: CP-02 Bounded local inference
The pilot MUST use a pinned model revision and expected weight SHA-256, CPU-only inference, greedy decoding, a fixed input-token and output-token budget and alternating raw/enriched order. It MUST NOT send evidence to an external inference API or use repository credentials. Resource and runtime facts MUST be measured.

### Requirement: CP-03 Reproducible paired receipts
Each completed case MUST record input and output tokens, exact raw output, mode, case identity and wall time. Offline evaluation MUST reject missing or duplicate pairs and inconsistent case identity, and MUST distinguish invalid and abstained outputs from correct labels. A completed run MUST preserve model identity, source revision, fixture identity and outcome counts. No result MUST authorize a merge.

## Constraints
Synthetic public cases only. No claims about historical PR defect recall or runtime equivalence; no automatic review publication.
