# Proposal: fp32-materialized-cache

## Motivation
FP32 cache restore returned incomplete Xet-backed data in run 46337314114 attempt 2.

## Current behaviour
Offline replay still attempts remote Xet access because the cached directory does not contain all model bytes.

## Proposed solution
Persist regular, hash-verified model files under a revision-specific directory and load them directly on a warm run.

## Specs affected
### New specs
None.

### Modified specs
- `default:reviewer/cpu-pilot`: require complete materialized snapshots before reuse.
  - Depends on (added): none

## Impact
FP32 model acquisition and its workflow cache only.

## Technical context
Reuse digest pins and exact restore/save pattern already proven by GGUF jobs. No public releases.

## Open questions
None.
