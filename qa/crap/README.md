# Reviewer advisory CRAP (#30)

Reuse Session Search's pinned Coverage.py/Crapper methodology (6e19f11c24969b970a8cd746eeea32cd108e4f), scoped to tracked Python reviewer modules. This first slice measures the unit suite, not native subprocess integration coverage. Branch coverage preferred, line fallback explicit, missing points UNKNOWN. Crapper's nested-unit limitations apply. CRAP >30 is an advisory prioritization signal, not a gate. No Sonar configuration or review authority changes.

Reproduce from a clean committed checkout with Python 3.11 and Node 24.20.0:

```sh
python -m pip install -r qa/crap/requirements.txt
qa/crap/run.sh /tmp/reviewer-crap-new
```

The job retains LCOV, Cobertura, and exact-head per-unit JSON for 14 days. Sonar auto-analysis does not consume these artifacts yet; importing coverage requires separate project-specific scanner configuration and must not weaken existing analysis. Do not interpret unit-only measurements as full keyless or live coverage.
