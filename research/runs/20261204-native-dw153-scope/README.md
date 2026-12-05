# Native functional review with explicit evidence scope (#30)

One prospective selected historical Dreaming Worker PR #153 (base
b8c1335, head d2125e2), unchanged DeepSeek Harness 900b52a and relay,
DeepInfra 1017 low/65536. Native read-only tools, full diff, 675 verified
text files, two omitted entries. Added only proactive evidence-boundary
guidance: use relative paths within the snapshot, report unavailable
external evidence as unresolved, continue with provided evidence.
No forced denial, new guard, permission expansion or replay of PR352.
Plan recorded in issue #30 before dispatch. One session under remaining
aggregate allowance, estimated admission threshold USD 0.40, no retry.

11 HTTP200/DONE responses, 23 relative-path tool calls, all delivered,
service success, 126.973s. Both changed files fully read (395 lines),
five files observed; zero findings, two unresolved items. No scope
rejection. All request/response digests checked, source unchanged.
The model judged the refactor apparently equivalent but did not claim
test execution or full replay. No unqualified new functional defect.

Independent evaluator: exact head replay.py and test_replay.py extracted
and verified; all 11 existing tests passed in isolated temporary
directory. Then downloaded the three exact data files from the pinned
public Hugging Face dataset revision bd361209720f27a2383857e314c554476bc81c5c
using the documented reproduction procedure. Their SHA256 values match
the script's pinned hashes. Full replay passed the documented JSON
equality criterion against the archived result.json. Byte equality was
false; do not claim identical serialization. Actual replay output
531109 bytes, digest in aggregate.json. Temporary data removed. No
target repository mutation or new inference by the evaluator.

Estimated session USD 0.0080829616. All eight live-session usage totals
matched one December DeepInfra billing group exactly, reported cost
10 cents vs sum of estimates USD 0.0966066556. Aggregate reconciliation,
not a separate exact invoice line for this session.

This establishes one actual functional review under proactive scope
guidance, not a causal comparison with unmodified instructions and not
a demonstration of graceful recovery after an outer scope rejection.
The preceding prompted synthetic denial experiments are separate.
No change to the actual relay enforcement or integration into QA.
