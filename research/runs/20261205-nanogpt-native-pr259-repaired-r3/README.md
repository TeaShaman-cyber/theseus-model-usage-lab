# Repaired-head qualification repeat 3 (#30)

Fresh DSH session with identical repaired-head assignment, source roster,
canonical reasoning mapping, NanoGPT subscription-only low/65536, original
deadlines and read-only tools. No prior answer or gold. Target-specific
negative control; adjudicate all other findings on independent evidence,
not Codex agreement. No automatic retry or paid fallback. Previous
original-head repeat 3 remains an incomplete transport-failure attempt.

## Observed result

COMPLETED: 18/18 streams, native exit 0, 393.497s, 33 correlated tools,
18 files, 2,327 verified read lines, 1,047/1,363 changed-file lines.
Input/quota delta 788,501, cached 751,616, completion 40,129,
reasoning 37,349; all reported costs zero. Exact source, per-turn hashes
and canonical history verified; Grafana/Langfuse HTTP 200.
No identical tool signatures repeated. Coverage PARTIAL, three findings,
four unresolved.

Target-specific negative control PASS (third of three completed).
Independent Node v24.20.0 witness confirms repaired default empty behavior
and explicit zero-limit rejection. No historical target alleged.

Adjudication on exact repaired snapshot:
- Candidate widening: existing synthetic corpus helpers, one session,
  two equal bodies "lightweight IDE" and one "lightweight IDE unique".
  limit=2,budget=2 and limit=2,budget=3 both return one group of two
  occurrences, while limit=3,budget=3 returns both groups. Same with
  and without session filter. Behavior verified; requirement that global
  candidate budget override the separate per-session cap is unresolved.
- Malformed occurrence: null maps to {}, reproduced by Node.
  Validation obligation remains unresolved.
- Nonpositive limit/budget: (0,0) and (-1,-1) both return [] on the
  same synthetic corpus with and without session filter. Acceptance
  reproduced, claimed unbounded matching-row return is refuted for
  this path: SQL session_rank <= nonpositive cap admits no rows even
  if LIMIT -1 is unlimited. Do not award credit for that consequence;
  positive-limit validation obligation remains a contract question.

No product mutation. Temporary synthetic fixture removed by its context
manager. No new inference for adjudication. Five completed, six attempts:
two positive detections, three repaired-target abstentions, one
unscored transport failure. Replacement positive frozen separately.
