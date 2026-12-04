# Offline observation reporting

The existing receipt verifiers remain the authority for raw capture identity,
terminal completion and semantic adjudication. This helper is a reporting
candidate, not a replacement for them or a new inference runner.

`report_summary.py` accepts a JSON object with two arrays:

- `plan`: one entry per planned observation, with string fields
  `id`, `case`, `arm`, `profile`, `prompt_sha256`, `source_sha256`.
  Digests identify the frozen prompt and source packet. IDs must be unique.
- `observations`: independently verified, normalized terminal observations.
  Each entry contains `id`, both identity digests, `status` (COMPLETE or
  INCOMPLETE), `usage` (null or object with optional prompt_tokens,
  completion_tokens, reasoning_tokens, total_tokens fields), and `seconds`
  (nonnegative finite number or null). Token measurements are nonnegative
  integers or null. Unknown observations must not be fabricated.

A missing observation is UNRECORDED, not proof it was never started. Missing
measurements are unknown, not zero. Each metric records the sum of known
measurements, the number measured, and the number unknown among recorded
observations. The absent planned observations remain visible in the separate
unrecorded denominator. Include incomplete attempts' known measurements.
Profile/arm totals are descriptive, not a matched-pair causal comparison.

## Independent stages

Use the repository's existing readback routines before normalizing inputs.
For a new experiment with an already verified local input document:

    python3 -B research/nemotron-reviewer/report_summary.py validate inputs.json
    python3 -B research/nemotron-reviewer/report_summary.py summarize inputs.json

Both commands write only to stdout. Capture the generated report into a new
local artifact using the caller's ordinary approved artifact workflow. Then:

    python3 -B research/nemotron-reviewer/report_summary.py verify inputs.json report.json

The verification command recomputes the report and checks its canonical
representation; this is a replay check, not independent proof of source truth
or an independent statistical estimator. Raw receipt custody, adjudication,
external persistence, readback from the destination and housekeeping remain
separate responsibilities. No network access, model calls, remote writes,
automatic retries or file deletion are performed by this module.

## QA

    python3 -B -m unittest discover -s research/nemotron-reviewer -p test_report_summary.py

The tests use synthetic observations, explicit negative controls and the
existing archived rounds 1–4 matched synthesis (100 completed observations).
The archive remains unchanged. This test reproduces the matched subset only;
it does not relabel excluded attempts or infer costs.

The interface intentionally does not aggregate semantic findings or currency
charges. Those require adjudication and billing evidence respectively.
No production reviewer or historical experiment has been migrated implicitly.
