# Proposal: cpu-review-pilot

## Motivation
Codex review quota is unreliable. Issue #28 investigates inexpensive, reproducible local model review.

## Current behaviour
No reusable reviewer packet or evaluation harness exists; earlier CPU studies are isolated.

## Proposed solution
Start with a deterministic offline paired-input and evaluation contract, versioned CPU runner pilot and portable QA.

## Specs affected
### New specs
- `default:reviewer/packet`: offline evidence and evaluation contract.
  - Depends on: none

### Modified specs
None.

## Impact
New Python package, tests, native SpecD lifecycle, advisory CRAP and Sonar coverage; no production review authority.

## Technical context
Repo Search #102 Btrfs compression, #246 CRAP and #272 Sonar; Dreaming Worker #97 and Model Usage #25/#27 compact evidence; Session Search historical review cases. Compare raw diff with evidence packet at matched budget. Native assembly is a separate runtime comparison; do not assume equivalence.

## Open questions
Model quality, runner costs, historical fixture suitability and runtime parity remain empirical questions, not blockers for the offline contract.
