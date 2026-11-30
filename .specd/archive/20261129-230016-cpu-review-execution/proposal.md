# Proposal: cpu-review-execution

## Motivation
Measure whether deterministic caller context helps a small open-weight CPU model review changes.

## Current behaviour
The offline packet contract exists but no actual reviewer inference has run. Previous Model Usage #27 tests compact evidence on another task.

## Proposed solution
Use synthetic matched positive/negative code changes, deterministic direct caller extraction, and pinned CPU Qwen generation. Record raw outputs and paired measurements without interpreting this pilot as Codex equivalence.

## Specs affected
### New specs
- `default:reviewer/cpu-pilot`: matched synthetic review execution.
  - Depends on: default:reviewer/packet

### Modified specs
None.

## Impact
One pilot module, tests and an isolated GitHub Actions workflow, no external inference service or automated approval.

## Technical context
Reuse Model Usage #27 pinned Qwen snapshot and Repo Search #102 resource receipts. The actual model weights dominate memory; no Btrfs or bare-metal change until measured pressure warrants it. Compare llama.cpp and llm.asm in a separate runtime parity slice.

## Open questions
Pilot effect, runner hardware and model suitability remain empirical.
