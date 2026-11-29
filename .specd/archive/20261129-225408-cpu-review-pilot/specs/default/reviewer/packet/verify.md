# Verification: Reviewer packet

## Requirements

### Requirement: RP-01 Exact evidence and no answer leakage
#### Scenario: Paired evidence
- **GIVEN** a valid case with diff, extra context and separate gold label
- **WHEN** raw and enriched inputs are built
- **THEN** only enriched contains the extra context and neither contains the gold field
#### Scenario: Invalid case
- **GIVEN** an empty diff or invalid revision or unexpected oracle
- **WHEN** packet construction runs
- **THEN** it rejects the case

### Requirement: RP-02 Bounded deterministic input
#### Scenario: Byte boundaries
- **GIVEN** repeat calls with identical non-ASCII evidence and a finite byte limit
- **WHEN** construction runs
- **THEN** output is identical, exact-limit succeeds and one-byte-short fails

### Requirement: RP-03 Explicit evaluation
#### Scenario: Classification
- **GIVEN** positive and negative cases with exact, abstained and malformed outputs
- **WHEN** evaluation runs
- **THEN** outcome counts distinguish true/false positives/negatives, abstention and invalid output
- **AND** no result grants review authority
