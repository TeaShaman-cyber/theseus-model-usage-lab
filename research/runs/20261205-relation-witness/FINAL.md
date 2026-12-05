# Completed deterministic relation witness pilot (#34)

Four fresh Lightning calls, two revisions x exact previous evidence control
and computed relation treatment. All four HTTP 200 / DONE / stop / strict
JSON; no retries or paid fallback. One in flight, same generation profile.
This is interpretation of supplied computed discrepancies, not a test of
independent search or a population-level causal estimate.

| Metric | Evidence | Evidence + relation |
|---|---:|---:|
| Target localized | 0/1 | 1/1 |
| Full target | 0/1 | 1/1 |
| Strict usable | 1/2 | 2/2 |
| Unsupported/refuted/unresolved findings | 0 | 0 |
| Incorrect QA attribution | 0 | 0 |
| Total tokens | 20038 | 28696 |
| Prompt tokens | 7140 | 7821 |
| Completion tokens | 12898 | 20875 |
| Sum request seconds | 102.117 | 134.882 |

Relation treatment total reported usage +43.2%. On defective case alone
10156 -> 17240 tokens (+69.8%). The fresh evidence control again missed
the CRAP target. The relation arm correctly identifies report.py line 45,
the scripts directory falling through the filter, and the 22 LCOV files /
zero report rows discrepancy. It does not claim that every file contains
a reportable function. Both fixed controls have no findings. The fixed
relation-arm assessment overgeneralizes the Python-only 54 eligible files
and zero unknowns to all language categories; noted separately from
findings, not proof of overall correctness.

Offline: CRAP 57 tracked Python paths under actual configured roots:
54 file-level candidates with FunctionDef/AsyncFunctionDef; three
no-function exclusions, zero unknown. A matched 34, missing 20; B matched
54, missing zero. All 20 omitted identities independently match the files
containing the 86 added exact report-unit identities in B; no removed
units. The candidate files have 86 AST definitions, a coincidence of
counts on this witness, not a general equivalence between AST and Crapper.
Map nine required literal paths: root-only 4 matched/5 missing on both
revisions; combined navigation and parsed presence 9/9 on both. The
consumer reads a different domain after correction, so the raw root
difference alone does not establish a defect. Scope-specific adapters;
do not infer arbitrary contracts from this finite-set check.

Five new relation tests PASS (including exhaustive three-element
partition, equal-cardinality differing identities, exclusion/unknown
conflict, no-function vs parse failure, excluded-but-present).
46 existing transport/lifecycle tests passed before admission.
All four exact response streams, identities, frozen plans, receipts,
offline projections, scoring and hashes retained. Repo Search lexical
48 corpora/zero unavailable; exact theorem usage context returned
DEGRADED for omitted/missing dependency chunks; no claim of formal Lean
verification of adapter. No production modification; actual billing
unknown.

Next: replicate relation treatment on a new family with a source-owned
scope obligation and a negative control where a nonempty raw discrepancy
is permitted. Evaluate whether model adds meaningful semantic judgment
beyond deterministic witness, with compact evidence and measured costs.
