# Protocol repair 03 — proactive known resume permission preflight

After the first held-out case reproduced both pre-dispatch permission defects,
subsequent eligible phase-2 resumptions do not intentionally repeat them.

For a phase-1 result that exactly satisfies the frozen clean-budget-stop
predicate, and only while phase2 state is absent, the proactive preflight:
1. verifies the phase1/checkpoint digest and zero existing phase2 state;
2. verifies retained root mode 0700 and review.patch.yml mode 0444;
3. changes only root 0700 -> 0755 and patch 0444 -> 0644;
4. records a receipt before the unchanged frozen cohort runner is invoked.

No source, assignment, model profile, request budget, DSH session state or
cohort_live.py bytes are changed. This is the union of protocol repairs 01 and
02, generalized only after both defects were observed with zero provider
dispatch on the first case.
