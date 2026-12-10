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
