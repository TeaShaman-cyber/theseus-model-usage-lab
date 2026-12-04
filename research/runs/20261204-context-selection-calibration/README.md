# Offline context-selection calibration (#30)

Two previously studied reporting cases, Session Search PR391 and PR352.
Only pinned local Git source objects are read; candidate code is never
executed. Scope is the respective experiment/QA directory, not the whole
repository. Python, shell and Markdown candidates included; other paths
listed as omitted. No model calls, index or dependencies added.

Literal AST subscript strings retrieve the independent ranking audit:
15 shared fields, versus zero for the other two Python neighbors.
Including dict literal and dict(...) constructor keys retrieves the
fixture generator as well (16/4/0 overlaps). These are syntactic features,
not resolved types, schemas or data-flow edges. The shared field signal
can have coincidences; dynamic keys, aliased constructors, external
dependencies and cross-directory relations are not resolved.

For CRAP, ordinary symbol search for main returns two unrelated entrypoint
names and misses the producer. Filename reference retrieves run.sh;
the specific fully qualified parser import retrieves compare_js.py and
test_report.py. Generic shared imports also retrieve unrelated modules
and must not be interpreted as a proven dependency.

selection.json reports two deliberately post-hoc case-specific selection
rules, not an independently trained or validated universal ranker.
Relevant-file labels are known from previous experiments; omitted files
are not proven irrelevant. File byte counts are not token counts or a
complete model prompt budget. No model-quality effect is measured here.
Existing fixture-only graph_evidence.py remains unchanged. This study
provides possible additional edge signals, not a production graph.

## Reproduce

From repository root, with the historical Git objects available in a
local Session Search clone:

    python3 -B -m unittest discover -s research/runs/20261204-context-selection-calibration -p test_study.py
    python3 -B research/runs/20261204-context-selection-calibration/study.py /path/to/theseus-session-search-lab

The generated result.json reproduces byte-for-byte. Three focused tests
and isolated Ruff E9,F pass. selection.json is the post-hoc analysis of
that result, with explicit rules and the previously known relevant paths.
No additional service or persistent index. No production changes.
