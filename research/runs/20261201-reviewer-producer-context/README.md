# Producer-context calibration candidate

The reasoning-off run produced a false-positive finding assuming that the
receipt could legitimately change the retained ranking. The symbol closure
had omitted the receipt producer. Preserve the earlier pinned input and add
three exact excerpts from the original reviewed revision: budget.py lines
1–17, trace_batch.py lines 1–7 and 97–114. These show the same card ordering,
whole-card prefix serialization and maximal-prefix checks, without supplying
the previous model answer, gold findings, later fix or witness. Selection
is manual, informed by the known failure: calibration, not held-out test.

The original segments and other fields are unchanged. The candidate adds
producer_evidence metadata identifying the appended excerpts; it does not
claim that the original graph automatically found them. Source SHA256s and
line coordinates verified against Git show. Completeness and QA coverage
remain UNKNOWN. This packet is not yet a runtime pin; no model call made.
Next compare the same task and reasoning setting with the expanded evidence,
while evaluating independently reproduced defects and false positives.
