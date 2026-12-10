# Protocol repair 01 — retained-root permission ordering

Observed after the first phase of case ss-pr530-f1d377b8.

Phase 1 ended at the preregistered 20-request cap with a clean recoverable
boundary: request_budget_exhausted, wire verified, source unchanged,
subscription verified, no conflicting reported cost, native not completed,
recovery NO_FINAL_LOCAL.

The first phase-2 launcher invocation failed before creating phase2 state:
the retained supervisor root had been returned to mode 0700 after phase 1,
and the launcher attempted to hash the native DSH home as user nobody before
restoring root traversal. The archived PR507 donor restored the root to 0755
before that check; the generic cohort launcher placed that chmod later.

Observed postcondition of the failed phase-2 attempt:
- retained root mode: 0700;
- phase2 directory: absent;
- dispatch reservations: 0;
- provider requests: 0;
- stdout bytes: 0;
- stderr SHA256:
  0788b04a35b1ae2d2e8c95776c82475c67ef09d4a50cd601003622b5e0abd2c3;
- NanoGPT remaining input quota unchanged at 56150947 after the attempt.

Repair is deliberately outside cohort_live.py so the frozen model-visible
runner/profile/assignment remains byte-identical. resume_preflight.py accepts
only an exact clean phase-1 budget stop with matching checkpoint digest and
no phase2 state, then changes only retained-root mode 0700 -> 0755. The normal
frozen cohort runner performs all subsequent phase-2 checks and dispatch.

This is a supervisor lifecycle repair, not a model retry or new session.
