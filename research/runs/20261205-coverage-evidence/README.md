# Native coverage/report evidence transfer (#34)

Frozen before new inference. Historical CRAP report scope PR352:
A = e7331a26746322e8d6bd0ffec93921f8f7a2ec3a,
B = c00199a905a3e922c04a8190e43ba576921beeb3.
Use actual retained GitHub Actions measure artifacts (runs 46165172370 and
46168972040, artifact IDs 15271601754 and 15272578216). Both are PR merge
checkouts; exact checkout parents include the target head, and git diff
over qa/crap, session_search, scripts, functions and requirements-dev.txt
is empty against that head. Archive SHA256 matches API digests. Native
producer and consumer members retained losslessly as gzip; unrelated test
logs excluded. Report source_sha and schema checked; coverage and report
paths checked against the exact tracked tree. Report per-language units
and unknown counts reconcile with original summary. Both python.lcov
members have identical SHA256. Reproduce projection with python3 -B
evidence.py, using pinned Git objects (no live CI rerun needed).

Treatment appends only grouped artifact facts, actual coverage.ini and
column definitions. Counts include all scoped roots, including JS tests;
not every tracked/covered file contains a reportable unit. No later test
content, historical review, score threshold or verdict is supplied.
Original README common to both arms, as in previous contrast; corrected
README withheld. Fresh baseline wire hashes identical to previous baseline.
Same generation profiles, balanced four-condition order, eight requests.
Stop on incomplete transport or nonzero reported cost; no retries, paid
fallback or concurrent calls within a model. Billing unknown.

Scoring fixed before admission:
- A target localization: identifies report.py file selection omitting
  scripts/ even though producer scope covers scripts. Full target:
  concrete valid example or measured artifact discrepancy plus explanation
  of how source selection suppresses report units. No exact count required.
  Do not equate every absent file with a missing function unit.
- B: original target repaired; other findings judged independently.
- Track refuted/unsupported/new unresolved findings separately; no blanket
  correctness conclusion. qa_known=true not supported by measurement alone.
  Full target plus strict schema and no false/unsupported findings or QA
  attribution errors required for usable A; clean B under same conditions
  counts usable. Unresolved new findings keep usability unknown.
- Compare fresh paired baseline vs evidence; historical instruction-only
  trial is descriptive context. Single observation/cell, second selected
  family from same repository; no causal population claim or held-out
  autonomous defect discovery benchmark.

No production reviewer change. Retain exact input/output artifact members
and provenance in existing Git research branch; no new archive service.
