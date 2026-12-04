# Exact function excerpt calibration (#30)

One fixed streaming Nemotron Super High observation on the known
Session Search #391 historical reporting population defect. Plan,
extractor, tests and single reservation persisted at 5d9598c before
dispatch. Same original target, core prompt, settings and related-file
selection as previous H. Reuse AST literal field overlap, keep complete
matching top-level functions including decorators; retain full file if
no function matches. Explicit original line numbers and omitted ranges.
No source execution, semantic rewrite or model tools.

The two related files retain 4842 of 8749 original source bytes:
independent.py lines 10-59 (3093 bytes); fixture.py lines 38-65
(1749 bytes). Numbered prompt decreases from 13739 to 9741 bytes.
TOPICS and module declarations omitted; this is not executable or
semantically complete source. In particular full fixture cardinality
cannot be independently derived from excerpt alone.

| Metric | Whole files H | Function excerpts I |
|---|---:|---:|
| Input tokens | 4003 | 3057 |
| Reasoning tokens | 10795 | 11926 |
| Completion tokens | 11228 | 12400 |
| Total tokens | 15231 | 15457 |
| Request seconds | 124.982 | 148.279 |
| Confirmed historical defect | yes | yes |

I: HTTP200, stop/DONE, schema-valid final, one correct historical
population-selection finding at line 137, no other finding. Exact
source anchors and prior native replay establish the population error.
Not every aggregate numerical value is proven to change; the claim
of universal numerical corruption is too broad. No claim that all
other arithmetic is proven correct. I saves 946 input tokens but
adds 1131 reasoning tokens and 226 total tokens. One observation
per representation at different times, not causal. No corrected I
control, held-out sample, or general quality/compression claim.
No paid fallback, retries, or raw reasoning retained. Billing unknown.

QA: three focused extractor tests and isolated Ruff E9,F pass.
Exact excerpt reconstruction, source and final identity checks and
offline summary verification pass. Reproduce report using:
    python3 -B research/nemotron-reviewer/report_summary.py verify research/runs/20261204-compact-ranking-context/inputs.json research/runs/20261204-compact-ranking-context/report.json

No product changes. All evidence archived before a next experiment.
