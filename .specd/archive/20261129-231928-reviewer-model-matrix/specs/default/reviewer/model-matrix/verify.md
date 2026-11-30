# Verification: Reviewer model matrix

## Requirements

### Requirement: RM-01 Pinned roster
#### Scenario: Immutable model identity
- **GIVEN** a roster key and a file
- **WHEN** size and SHA-256 validation runs
- **THEN** only exact bytes are admitted and unknown keys fail

### Requirement: RM-02 Label-bias control
#### Scenario: Opposite mappings
- **GIVEN** the same diff and evidence
- **WHEN** neutral prompts and decoders are built
- **THEN** the mappings swap BUG and CLEAN, preserve UNKNOWN and do not expose oracle or case ID

### Requirement: RM-03 Comparable receipts
#### Scenario: Complete arms
- **GIVEN** every case and arm with bounded token counts
- **WHEN** replay runs
- **THEN** semantic outcome counts are separate by mode and formulation
#### Scenario: Invalid evidence
- **GIVEN** missing or duplicate rows or excessive tokens
- **WHEN** replay runs
- **THEN** it fails explicitly

### Requirement: RM-04 Verified reusable artifacts
#### Scenario: Warm and corrupt weights
- **GIVEN** a cached artifact at the exact model digest
- **WHEN** weights are requested again
- **THEN** verified bytes are returned without a download and corrupt bytes are rejected
#### Scenario: Cold invalid download
- **GIVEN** a cache miss and an incomplete or wrong download
- **WHEN** acquisition runs
- **THEN** no final cache file is published
