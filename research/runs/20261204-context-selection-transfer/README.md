# Context-selection transfer (#30)

The prospective plan and selector were frozen remotely in 9b776f3
before reading ranking results. Three new function-seed retrieval cases
from historical merged PRs; their existence and PR file metadata were
known. This is a retrospective transfer check, not a blinded study.

| Case | Candidates | Composite files | Composite bytes / candidate bytes | Known test recovered: frozen symbol / composite / native grep |
|---|---:|---:|---:|---|
| Session Search #190 grouping | 53 | 6 | 55521 / 511833 | no / no / yes |
| Dreaming Worker #138 compact | 20 | 2 | 8849 / 63048 | yes / yes / yes |
| Dreaming Worker #153 replay | 2 | 2 | 16760 / 16760 | no / yes / no |

The frozen composite recovers two of three positively verified test files,
versus one for its original symbol-only channel. The stronger post-hoc
native git grep baseline also recovers two, but a different subset.
For grouping, the original references regex excludes dots as token
boundaries and misses qualified calls at test lines 39 and 48.
The target has one literal key, text, which is not discriminative; generic
benchmark.py filename matches also tie with unrelated experiments.
For replay, shared fields recover the test checking the helper indirectly
through simulate. It does not mention the helper symbol.
For compact, both methods recover the direct roundtrip tests.

A retrospective union of native grep and the frozen composite would
recover all three known tests. This is an analysis of this sample, not
a prospectively validated policy. Preserve native grep as the baseline
and test the union on another fixed set before adopting it.
The frozen selector is intentionally unchanged. File sizes measure
retrieved candidate source bytes, not complete prompt/token usage.
One relevant test label per case is not complete relevance ground truth;
no precision, defect-detection or repository-wide recall claim.
No candidate code execution, model calls, raw user data or product changes.

Reproduce from repository root with the pinned Git objects available
in local clones of theseus-session-search-lab and theseus-dreaming-worker:

    python3 -B -m unittest discover -s research/runs/20261204-context-selection-transfer -p test_transfer.py
    python3 -B research/runs/20261204-context-selection-transfer/transfer.py /path/to/checkouts
    python3 -B research/runs/20261204-context-selection-transfer/evaluate.py /path/to/checkouts

Three tests and isolated Ruff E9,F pass; result.json and evaluation.json
reproduce byte-for-byte. Existing calibration extractors reused.
