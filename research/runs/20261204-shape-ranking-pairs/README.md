# Paired literal-shape replication (#30)

Frozen schedule e5ea089: repeat the original in reversed order J/I, then
historical corrected I/J. Same streaming Super High settings and related
source bytes; corrected source pinned to 1d1c70cb1156b40f1a6ab7682fc59de06b58ea68.
No paid fallback or retry. Stop on first unavailable terminal response.

| Original observation | I total | J total | J vs I |
|---|---:|---:|---:|
| Previous calibration | 15457 | 10158 | -34.28% |
| Prospective reversed-order repeat | 9750 | 11784 | +20.86% |

Repeat reasoning tokens I=6291, J=8135; times I=89.202s, J=123.409s.
All four original observations detect the supported historical population
mismatch; the two new responses are HTTP200, stop/DONE and schema valid.
No additional confirmed findings. Both new claims match pinned target/audit/
fixture lines. Assertions of correctness beyond that scope are unverified.
The two-observation descriptive means are I=12603.5, J=10971 total tokens
(-12.95%); this is not a robust estimate, a causal conclusion, or independent
replication across tasks. The sign of the token contrast reverses. The audit
already supplies population cardinality, so the shape hint is useful for
source-derived reconstruction but its incremental value for this specific
finding remains unknown.

Corrected I was admitted and its dispatch marker exists. The execution call
returned an assertion failure on a repeated admission check. Readback found
commit 2197070, no terminal result and no matching process at 16:34:52 UTC.
The cause of the missing terminal record, provider outcome, duration and
usage remain UNKNOWN. No redispatch. Corrected J was never admitted. The
frozen cohort is stopped: 4 planned, 3 admitted/entered, 2 complete, 1
interrupted without terminal receipt, 1 unstarted. The generic report marks
both absent observations UNRECORDED; execution-ledger.json distinguishes
interrupted from unstarted. No negative-control quality conclusion.

The next prospective cohort should use a verified attempt lifecycle with
terminal/recovery receipts independent of the interactive command transport,
then evaluate paired representations on multiple distinct ordinary-correctness
cases and corrected controls. Preserve uncertain dispatches and stop policy.
No production changes or account billing claim.
