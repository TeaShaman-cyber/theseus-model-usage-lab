# Task-conditioned materialized evidence (#23; related #49)

Synthetic complete-replacement order ledger: 12 keys, 96 events, fixed
checkpoints at 24, 48, 96. This is a new domain-specific representation
pilot, not the previously rejected age/lexical eviction policy.
Each event replaces every field for one key. Keep the last complete
event per key, including cancellations, with its original sequence
number. The authoritative immutable ledger remains in plan.json.

Seven focused tests cover replacement, cancellation, restoration,
incremental reduction, order validation, empty input and a history-loss
counterexample. Indexed and independent reverse-search ground truth
agree at all three checkpoints. Exact latest record and source identity
verified for every key; projected answer and original evidence IDs equal
the full-prefix oracle. A different historical prefix can produce the
same current snapshot: this projection cannot answer arbitrary
historical queries. Partial updates, noncommutative operations, ambiguous
ordering or changing task semantics are outside its scope.

Frozen contrast: full prefix vs 12 latest records, identical instruction,
model DeepSeek 1017 thinking, automatic subscription-only NanoGPT,
requested low effort, max output 2048. Three paired checkpoint queries,
alternating order, six attempts maximum. This is fixed supplied data,
not a real live agent loop or DSH history rewrite. No actual tools,
private histories or production change. Score strict final text,
integer total and ascending evidence IDs separately. Record reported
input/output/cache usage, subscription debit and independent billing
readback; do not infer actual cache behavior from byte counts.
No retry, paid fallback or expansion. Stop on failed admission,
incomplete stream, unexpected tool calls or ambiguous charge.
