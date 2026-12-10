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

## Observed results

| Arm | Exact tasks | Evidence events | Input tokens | Output tokens | Sum seconds |
| --- | ---: | ---: | ---: | ---: | ---: |
| Full | 3/3 | 14/14 | 5602 | 2524 | 19.649 |
| Latest | 3/3 | 14/14 | 1618 | 1455 | 13.242 |

All six strict answers, completed streams and billing readbacks passed.
Reported input reduction 71.1%; per-checkpoint 40.2%, 66.8%, 82.5%.
All six explicitly reported zero cached tokens. Observed subscription
debit 7220; recorded monetary cost zero. Unknown upstream identity.
One realization per condition; timing and output differences descriptive.
Fixed checkpoint presentation, not a native DSH session or general
history-eviction policy. Complete replacement semantics and known
current-state query are prerequisites; no arbitrary history equivalence.
The offline invariant preserves current records and their source IDs,
not the full historical trajectory. No production change.

Frozen plan read back by exact Git commit on reviewer VM. The seven
offline tests passed there as well. run_pair.py is the actual bounded
runner, with one pair per invocation (0, 1, 2). It refuses previously
reserved requests; do not rerun an already dispatched experiment.
Sanitized results and runner transferred to main VM and verified.
Raw SSE not retained; stream digests are observed, not replayable.
No account balances or request IDs committed.
