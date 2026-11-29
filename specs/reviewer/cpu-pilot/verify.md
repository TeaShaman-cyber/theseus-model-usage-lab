# Verification: CPU reviewer pilot

## Requirements

### Requirement: CP-01 Matched evidence generation
#### Scenario: Matched case
- **GIVEN** a synthetic pair with equal change and opposite caller intent
- **WHEN** packets are constructed
- **THEN** raw diff matches exactly and enriched context differs without an oracle field
#### Scenario: Invalid caller
- **GIVEN** missing or ambiguous target or no direct caller
- **WHEN** static extraction runs
- **THEN** it fails explicitly

### Requirement: CP-02 Bounded local inference
#### Scenario: Real CPU generation
- **GIVEN** the pinned Qwen weight snapshot and measured runner resources
- **WHEN** the workflow executes
- **THEN** greedy CPU generation records bounded actual tokens and timing for all pairs
- **AND** the receipt records source and model identity

### Requirement: CP-03 Reproducible paired receipts
#### Scenario: Exact paired evaluation
- **GIVEN** the complete set of case/mode outputs
- **WHEN** offline evaluation runs
- **THEN** counts separate correct, incorrect, abstained and invalid outcomes
#### Scenario: Broken receipts
- **GIVEN** a missing, duplicate or unknown case/mode
- **WHEN** offline evaluation runs
- **THEN** it rejects the receipt
