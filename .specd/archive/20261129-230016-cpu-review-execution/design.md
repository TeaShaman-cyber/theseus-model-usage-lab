# Design: cpu-review-execution

## Non-goals
Historical PR benchmark, model swarm, runtime parity or review authority.

## Affected areas
- `src/reviewer/pilot.py`
- `tests/test_pilot.py`
- `.github/workflows/reviewer-cpu.yml`

## Approach
Three paired synthetic changes; use AST to extract caller context and unified diff with zero context. Raw/enriched inputs share the exact diff, source revision and model. Alternate order; verify exact weights before loading. Preserve all decoded outputs, token IDs, timings and offline outcome summaries. The offline evaluator does not call a model.

## Testing
TDD fixture, input isolation and receipt completeness. Actual hosted CPU run with model hash, resource receipt and separate offline replay.
