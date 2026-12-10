# Protocol repair 02 — immutable patch rewrite before same-session resume

After protocol repair 01, the second phase-2 launcher invocation again failed
before provider dispatch. The retained root was traversable, but phase 1 had
left review.patch.yml mode 0444. Phase 2 needs to rewrite that file because
the loopback relay port is newly allocated for each supervisor invocation.

Observed postcondition:
- retained root returned to 0700 by the frozen runner finally block;
- review.patch.yml remained 0444;
- phase2 contained only an empty turns directory;
- dispatch reservations: 0;
- provider requests: 0;
- provider responses: 0;
- result.json: absent;
- stderr SHA256:
  dbd5f49c03d09b8a383f2caaab0425771cc9033c3a87c7cdf3cf196945853dbb;
- NanoGPT remaining input quota unchanged at 56150947.

The second bounded preflight refuses any provider/terminal artifact, verifies
the clean phase-1 checkpoint, archives the empty failed phase2 directory, then
changes only retained-root 0700 -> 0755 and review.patch.yml 0444 -> 0644.
The frozen cohort runner then rewrites the patch with the new loopback port and
returns it to 0444 before starting DSH.

No model-visible source, assignment, profile, model, request budget or frozen
cohort_live.py byte is changed.
