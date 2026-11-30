# Design: fp32-materialized-cache

## Affected areas
- `src/reviewer/pilot.py`
- `tests/test_pilot.py`
- `.github/workflows/reviewer-cpu.yml`

## Approach
Copy verified snapshot files into an ordinary directory keyed by revision. Validate the complete pinned file inventory on cold and warm paths. Restore and save the materialized directory rather than the provider-specific cache. The runtime loads the local path directly.

## Non-goals
No release publication or changes to model or inference settings.
