# Design: reviewer-model-matrix

## Non-goals
Historical defect recall, runtime speed parity, production review, automatic merge.

## Affected areas
- `src/reviewer/matrix.py`
- `tests/test_matrix.py`
- `.github/workflows/reviewer-matrix.yml`
- `.github/workflows/reviewer-pr.yml`
- `.github/workflows/reviewer-cpu.yml`
- `research/reviewer-cpu/review_pr.py`
- `tools/specd/check-diff.py`

## Approach
Use a fixed model registry and hash-pinned binary archive. One llama-server loopback process per hosted job, same sampling parameters and bounded request count. Preserve each exact output, measured token counts and timing. Offline summarize independently; expose model failures as failures.

## Testing
TDD roster hash, paired prompt isolation, mapping, complete row inventory and token bounds. Hosted execution is a distinct empirical witness.

Reuse Repo Search pinned restore/save pattern. Persist public artifacts only, exact content keys; verify before use and save before inference. No public release or credential cache. Cold download is bounded; warm reuse avoids upstream acquisition.
