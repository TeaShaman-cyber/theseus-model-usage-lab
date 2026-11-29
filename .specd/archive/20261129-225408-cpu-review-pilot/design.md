# Design: cpu-review-pilot

## Non-goals
Production review, external provider calls, model quality equivalence or bare-metal execution.

## Affected areas
- `src/reviewer/__init__.py`
- `src/reviewer/packet.py`
- `tests/test_packet.py`

## Approach
Immutable case input, deterministic JSON serialization, strict label parsing and outcome counters. Use native unittest, requirement-linked tests and existing CRAP/Sonar patterns. Separate model execution and hardware experiments from the offline contract.

## Testing
Red/green tests for paired evidence, malformed cases, exact byte boundaries and evaluation; native SpecD validation and exact-head CI.
