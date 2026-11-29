# Proposal: reviewer-model-matrix

## Motivation
Pilot A Qwen 0.5B predicted BUG on every case. Avoid dependence on one model family.

## Current behaviour
One CPU FP32 runtime and one label formulation; no cross-family controls.

## Proposed solution
Use a common pinned llama.cpp CPU runtime and isolated GGUF matrix jobs. Compare the same cases with both original and permuted neutral labels.

## Specs affected
### New specs
- `default:reviewer/model-matrix`: bounded cross-family inference and comparable receipts.
  - Depends on: default:reviewer/packet, default:reviewer/cpu-pilot

### Modified specs
None.

## Impact
One experimental runner module and tests, a hosted workflow and documented roster. No production reviewer.

## Technical context
User requested Microsoft Phi and diverse models. Public pinned GGUF files: Qwen, SmolLM2, IBM Granite, Phi-3 and Phi-4. LFM2 license pending. Same cases, prompts and decoding budgets, separate model jobs; quantify label bias rather than hide failures.

## Open questions
Runtime compatibility, discrimination, and useful complementary errors are empirical.
