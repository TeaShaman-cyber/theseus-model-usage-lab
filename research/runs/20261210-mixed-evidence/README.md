# Mixed temporal evidence restoration (#23)

Reuses the earlier calibration ledger plus two appended complete replacement
events for ORD-05 (cancellation and restoration). Not held-out or a new
population sample. Typed current-state, historical as-of and per-key
cancellation-history questions, all at fixed archive revision 98.

Full baseline receives all 98 events for each question. Restored arms receive
the complete latest-per-key snapshot at the requested checkpoint (12 records)
or the complete key history (10 records). Two historical questions have
additional deliberately insufficient current-snapshot controls, which must
answer NEED_ARCHIVE rather than guess. The restoration packet is predetermined
by the typed question and exact archive, not selected by the model's answer.
Each model call is an independent fixed-payload request, not a live multi-turn
session. The sequential control+restored cost measures an explicit two-call
fallback protocol, not actual autonomous retrieval latency.

Eight focused RED/GREEN tests, source identity and independent reverse-scan
oracle. Same question, system instruction, model and settings within arms;
coverage declaration and records differ. No history deletion, production
change, actual tool execution, personal data or private model reasoning.
Freeze exact request hashes and runner before dispatch. Eight attempts
maximum on subscription-only route, no retry or paid fallback. Record strict
answer, evidence, abstention, input/output/cache usage, billing, and time.
Count every missing-control request in fallback cost. Direct routing cost
excludes these controls and represents a separate policy, not a free recovery.

## Observed results

| Policy | Calls | Exact task answers | Input | Output | Sum seconds |
| --- | ---: | ---: | ---: | ---: | ---: |
| Full archive | 3 | 3/3 | 9449 | 2904 | 19.630 |
| Direct typed restoration | 3 | 3/3 | 1626 | 1052 | 12.535 |
| Explicit two-call fallback | 5 | 3/3 | 2753 | 1330 | 18.984 |

Both deliberately insufficient controls correctly returned NEED_ARCHIVE.
This is a successful abstention, not a malformed task answer, despite the
runner's numeric-answer format_valid field being false for these controls.
All eight streams completed with stop, all eight exact expected responses,
six numeric answers with exact source evidence IDs, no actual tool calls.
Input saving relative to full: 82.8% direct, 70.9% including both controls.
The direct and fallback policy aggregates share the same restored responses;
they are not independent experimental replications. Fallback restoration
was predetermined; no inference-based router or live agent session tested.
All eight explicitly reported zero cached tokens; matched billing, zero
recorded monetary cost, combined observed subscription debit 12202.
One observation per arm, reused calibration ledger, unknown effective
upstream. Timing and output differences descriptive. Offline archive
selection latency and I/O cost not included in the model-call timings.
Raw SSE not retained; stream hashes are observed digests.
No production change or general eviction claim.

Frozen plan, generator, selector, tests and actual runner were committed
before dispatch and verified at reviewer VM. Results transferred to main VM,
hashes and all eight receipts independently checked.
