# Next historical pairs: preflight, not inference

Existing independent witnesses, not Codex agreement, determine target
eligibility. Preserve whole historical diffs and exact snapshots.

1. Session Search #352: CRAP report excludes covered operational Python
   scripts. Original e7331a26746322e8d6bd0ffec93921f8f7a2ec3a,
   repaired c00199a905a3e922c04a8190e43ba576921beeb3,
   base 8418e9da22c9e7a20fe28dec80e0b5c9afc3e17e.
   Original/repaired diff 43,603/45,628 bytes, 16 changed files,
   368 regular UTF-8 text blobs on each head. Exact retrospective CI
   artifact comparison recorded at d7cf9121d4247b3ad59b535c176fbc93d0ccf706
   research/runs/20261205-nanogpt-crap and 20261204-historical-report-scope.
   Earlier DeepInfra native #352 attempt incomplete; do not score as miss.
   Recheck exact snapshot and admissibility before native launch.
2. Dreaming Worker #91: explicit reported-zero predicate rejects
   coercible missing/malformed cost values. Original
   170dd06cb9dd9ee1a5b2b086af53ff8dd6d8bc8f, repaired
   abb0decd77d3f89316df0bef6d82929b8c1b9525, base
   2b63396e7c03f01f209c66f6fb4c5be15a6f5d57.
   Original/repaired diff 78,054/78,432 bytes, five changed files,
   366 regular UTF-8 blobs plus two unchanged symlinks.
   Exact predicate replay 8/14 versus 14/14 decisions in
   d7cf9121d4247b3ad59b535c176fbc93d0ccf706
   research/runs/20261204-historical-cost-evidence.
   Existing strict PR259 runner cannot materialize symlink-containing
   tree. Before launch reuse established safe text-snapshot omission
   mechanism, explicitly account for both paths; do not dereference.
3. Dreaming Worker #138 has a verified fractional-count witness but
   entire historical diffs exceed current 524,288-byte admission boundary
   (4,665,153 original, 4,667,351 immediate repaired, 4,348,345 final).
   Defer whole-PR run rather than silently truncate, or separately
   preregister a scoped historical revision interval. Not selected for
   this pilot's two further full-PR pairs.

Read-only preflight on exact public Git objects; temporary donor
repositories removed. No model requests, changes to model-facing task,
or production QA changes. #352 and #91 are candidates with independent
behavior witnesses, not proof of overall clean repaired revisions.
