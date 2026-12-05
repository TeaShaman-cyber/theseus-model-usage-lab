# Reviewer latency and integration research (#30)

Owner approved comparing reviewer latency against observed Codex workflow,
and considering fast, deep and exploratory review roles without changing
the present mandatory QA pipeline. Goal: preserve atomic PRs and fast
feedback rather than increase batch size to amortize a slow reviewer.

## Measured comparison (2026-12-05 UTC)

Read-only GitHub sample of up to 30 latest merged PRs per repository,
178 distinct PRs across six repositories. 66 final-head responses with
a matching preceding manual @codex review comment, 65 with only one
eligible manual trigger. Exact observed PR/head identities, timestamps
and coverage in github-sample.json; reproducible acquisition measure.py.
Mean 105.79s, median 99s, nearest-rank P90 146s, max 220s;
62/66 at or below 180s. Single-trigger sample median 99s.
This is time from manual comment to visible matching result, not measured
model compute time or causal confirmation of the trigger. Commit timestamps
are not push timestamps. Latest merged-only sample excludes unresolved
attempts and does not establish an unconditional success rate or SLA.
Automatic review timing, repeated historical attempts and unavailable
receipts are not imputed. Lines changed are only a size proxy, not risk.

Five completed canonical NanoGPT PR259 runs: see deepseek-comparison.json.
All have partial evidence coverage, no completion within 180s.
The comparisons differ in assignment and tooling; not a controlled
model-speed benchmark. Prior failed runs remain in their own attempt
register and are not considered clean. PR352 active trial remains unchanged.

## Research criteria, not production policy

- Fast atomic-change lane: provisional 60–180s feedback target, compare
  independently verified findings and completed clean/negative controls;
  no new mandatory gate until qualified. Run existing deterministic
  checks and review in parallel when independent.
- Deeper risk-proportional lane: provisional 5–15min target; consider
  contract, architecture, concurrency, data integrity and cross-module
  changes, not just diff size.
- Exploratory review: outside the PR merge critical path, on an immutable
  revision; actionable verified findings can feed normal Issue/PR work.
  No automatic promotion, no access expansion, no unbounded inference.

Capture start, first externally emitted evidence-backed candidate, its
independent verification time, final review, and completion status.
Separate time-to-candidate from time-to-confirmation; no observation
means unknown/censored, not zero. Existing final-JSON-only DSH profile
can measure final response availability but cannot measure first useful
finding inside private reasoning. Earliest relevant source delivery is
an evidence-availability metric, not a finding. A future separate
checkpoint protocol should be evaluated without interrupting the active
cohort or equating a deadline with a clean verdict.

At 180s and 900s report fraction of all admitted trials with completed
verified result, partial evidence, failure or still pending. Include
transport retries and queue time in end-to-end wall time; report
physical attempts and known/unknown usage separately. Compare on
matched revisions; count verified unique findings and false positives,
not agreement with Codex. No arbitrary forced early synthesis in the
already approved qualification series. No production QA changes.
