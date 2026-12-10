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
