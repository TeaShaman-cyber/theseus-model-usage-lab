# Reviewer packet

## Purpose
Compare local model decisions using reproducible, bounded, public evidence without granting merge authority.

## Requirements

### Requirement: RP-01 Exact evidence and no answer leakage
A case MUST identify an exact source revision, nonempty diff, candidate-visible evidence and separate oracle. A raw input MUST exclude enrichment and oracle; enriched input MUST contain the same diff plus deterministic evidence. Neither input MUST include the expected verdict. Missing or malformed fields MUST fail explicitly.

### Requirement: RP-02 Bounded deterministic input
Packet construction MUST produce identical bytes for identical input and mode, and MUST reject input exceeding the caller's UTF-8 byte budget rather than silently truncate. Byte limits MUST NOT be reported as token counts.

### Requirement: RP-03 Explicit evaluation
Only exact BUG, CLEAN, or UNKNOWN labels MUST be accepted; other output MUST remain INVALID. UNKNOWN and INVALID MUST NOT count as a correct negative. Evaluation MUST expose separate outcome counts and MUST NOT imply merge approval.

## Constraints
Offline pure functions, synthetic public fixtures first, no provider calls, no automatic review comments or merge action.
