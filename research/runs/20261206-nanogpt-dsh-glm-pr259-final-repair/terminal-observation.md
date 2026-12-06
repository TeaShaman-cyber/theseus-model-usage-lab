# GLM 5.4 Thinking full PR259 terminal observation (#30)

Exact runner 753ee071e98a71abbeea2df5157ed3e8020623db.
Systemd invocation 708e668855c14fda92a3cf5859e68376: success.
COMPLETED/PARTIAL, 229.385s, 8 logical/physical requests, 23/23
correlated tools (15 read, 2 glob, 6 grep), no identical repeats.
One scope denial acknowledged, zero transport retries. 301 source
hashes, wire receipts, native final identities and cross-turn reasoning
history (8/8) independently verified. 11 files, 1334/1356 target lines;
22 unread lines in test_exact_text_grouping_conformance.py.
Five anchored candidates and six unresolved questions.

First final after seven requests: single fence extracted, invalid JSON.
One same-session diagnostic continuation (22.839s provider exchange)
produced plain valid JSON; strict validator accepted. Original final,
prior tool evidence and both phases retained. This is the first observed
successful spontaneous full-PR output correction in this series, not
a restart or a transport replay.

235262 reported input, 6568 reported reasoning tokens, reported cost 0.
Account quota delta 470524 (exactly 2x), remaining 43736447. Same
accounting discrepancy previously observed with Kimi; cause UNKNOWN.
Do not equate subscription quota consumption with monetary charges.

Independent adjudication:
- Malformed occurrence coercion previously reproduced at identical head;
  whether all provenance fields must be mandatory remains a contract issue.
- Top-K occurrence conservation is a contract ambiguity, not a proven bug.
- Empty default merge throws GROUP_RESULT_LIMIT_INVALID, null throws
  TypeError; known historical target found. GLM incorrectly claims {}
  throws GROUP_RESULT_LIMIT_INVALID; actual {} and 42 throw GROUPS_INVALID.
  Expected GROUPS_INVALID on valid empty input is also not established.
- Deterministic tie/repeat coverage gap supported by prior same-head audit.
- New negative-limit flat recall regression independently reproduced:
  exact base search.py returns zero rows at limit=-1, head raises
  CANDIDATE_BUDGET_BELOW_RESULT_LIMIT on the same synthetic corpus.
  Controls limit=0 and 1 return equal counts on both. Base module loaded
  with head dependencies; not a full base checkout. Low-severity edge
  case; whether negative limits are supported remains a policy question.
- Targeted Python tests 18/18 and JS grouping tests 8/8 PASS.
  FTS5 test uncertainty removed by independent execution.
  Do not count all five candidates as confirmed defects.

Wire seconds by turn: 5.468, 3.196, 3.784, 6.039, 81.908, 8.953,
92.429, 22.839. 1334 target lines observed by fourth request;
no additional target coverage thereafter. Much lower wall time and
reported input than the observed MiMo/Kimi full runs; single trial,
different stochastic realizations and model-specific profiles.
Still above the 180s fast-lane target; no production ranking.

CI 47634105415 SUCCESS (mock and CRAP advisory).
Receipt SHA256 8d5812c003abf35d207ad66e8dd761aeb01c942d66e597af145d6102d179a3d2
Exit SHA256 52001d3bf0afcc9e36e51da00d2b01f8defcaf047570a2dbefbcf0225cae71b5
Initial final 1f12a5f673590fa0eb607314f128ff9f7fec9ecdd8e6ef1e4d55a7412763d28d
Corrected final 18a735b5d1c6aaf116d0af0351c61f7a1b9ea18d61e4964f64ba887a2ae0a868
Trace 05ed8d1313d6d180d883506d95da106d, Grafana/Langfuse HTTP200.
No new inference or production changes during terminal status audit.
