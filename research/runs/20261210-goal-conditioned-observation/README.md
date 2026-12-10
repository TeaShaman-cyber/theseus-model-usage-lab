# Goal-conditioned observation economy (#23)

Cross-project transfer from Semantic Evidence #159, research commit
b2e08ea0b320206a5e2c7536d2bc244a3f9af387:
observation_value.py copied byte-for-byte from research/resilient-cache.
Its assess helper is used to establish uniformity of the target over
the remaining declared hypotheses, independently of selection cost.
Mathlib Function.FactorsThrough (d13f23b723b8a846827a245b89c10fc7d3f11612,
Mathlib/Logic/Function/Basic.lean:838-841), exact context retrieved by
Repo Search d9f0462ef8da465f9a5f557ceaadc1e7. This definition motivates
the condition, not a proof of Python or Harness correctness.
Initial discovery degraded; targeted evidence search 44f6156171984d9d95c897a54e6f7518
checked 54 corpora with two timeouts; exact relevant context FOUND.
No new theorem or imported solver.

Independent fictional fee task: 48 explicitly enumerated possible
states (eligibility, waiver, units, rate), three goals: fee, units,
chargeable. Each observation returns an exact field from an authored
record or is unavailable. Completeness relative to the declared domain
is checked before any conclusion. Unresolved target values remain
unknown. Unknown or missing observations never become negative facts.
Stopping rule: exact uniformity of the target over remaining states.
No claim about unmodeled real states.

Freeze calibration, implementation, tests and reveal protocol before
reveal. 48 calibration records, cost weights 3/1/5/8; exhaustive search
over 24 acquisition orders per goal, minimizing synthetic acquisition
cost. All three goals reuse the same observed calibration records.
No live retrieval or measured money/tokens/latency; units are a declared
cost model. Count the full acquisition cost of calibration separately
from offline counterfactual ordering evaluations.

Reveal: three panels of 96 records, seeds and distributions in
experiment.py, recurring distribution, hidden distribution shift with
unchanged declared scope, changed scope and cost weights. Compare
all-field baseline, fixed-order early stopping, cheapest-field early
stopping, learned ordering with exact declared scope/cost/goal match,
and stale unchecked economic ordering. Unchecked still uses the same
independent sufficiency check, never bypasses correctness. Guarded
mismatch defaults to fixed order. No automatic retraining, promotion,
or inference of currentness merely from matching scope.
Score exact answers against independent oracle. Exhaustive finite
controls enumerate all orders, goals, states and missing-one-field
patterns and compare against an independent conditional-state oracle.
No formal proof, no LLM, no live agent loop, no production modification.
Eight focused RED/GREEN tests; this standalone research is outside
the production Harness test gate. Run in scratch copy to preserve
frozen outputs: python3 -B -m unittest -v test_policy;
python3 -B experiment.py train; python3 -B experiment.py reveal.

## Observed results

All 4320 policy-answer comparisons in the three reveal panels matched the
independent oracle. Exhaustive finite controls: 17280 comparisons, 13248
determinate answers and 4032 justified abstentions; zero mismatches.
Eight focused tests passed. These counts are repeated comparisons in a
finite constructed model, not independent samples of real user requests.

| Policy | Recurring | Hidden drift | Declared change |
| --- | ---: | ---: | ---: |
| All observations | 4896 | 4896 | 5760 |
| Fixed early stop | 1781 | 1515 | 2494 |
| Cheapest early stop | 1309 | 1667 | 2718 |
| Guarded learned | 925 | 1283 | 2494 |
| Unchecked learned | 925 | 1283 | 1788 |
| Structural goal-aware (post-reveal) | 925 | 1283 | 1822 |

All costs are authored observation units. Calibration full acquisition
816 units; 3456 offline policy evaluations, not measured execution cost.
Guarded learned order admitted recurring and hidden-drift panels; exact
scope/cost mismatch in declared-change panel uses fixed fallback.
Hidden drift fee 434 vs fixed 358 (21.2% higher); chargeable 369 vs
293 (25.9% higher). Correctness unchanged. Aggregate hides these losses.
An applicability guard cannot detect all distribution shifts.

Post-reveal diagnostic.py compares an untrained structural order:
units goal observes units first, other goals observe cheaper gate first
then other gate, then remaining fields by declared costs.
It exactly matches learned recurring/hidden-drift aggregate cost without
the calibration cost, and is cheaper than guarded fixed fallback after
declared change. The stale unchecked order is cheaper on this changed
distribution (1788 vs 1822); rejecting stale lessons guarantees no
economic advantage and is not required for semantic correctness here.
It still uses the independent sufficiency test. Do not select a policy
on this reused panel and claim held-out validation. No evidence that
learning beats this simple structural baseline on these scenarios.

Disposition KEEP-AS-RESEARCH. Prioritize task-conditioned sufficiency and
cheap structural baseline; learn only residual economic decisions where
structural selection does not already solve the problem. Next use
independently authored document questions, explicit source availability
and measured retrieval/context costs; keep deterministic sufficient
evidence checks separate from learned order. No runtime change or live
inference. No Lean proof or actual provider cost measurement.
