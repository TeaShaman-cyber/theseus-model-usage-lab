# Native reviewer distributed evidence / initial context (#49)

Fresh authored reading-room timetable fixture, two independent functional
regressions in schedule.py. Current booking and active settings reside in
booking.py and policy.py; authoritative requirements in TIMING.md and
BILLING.md. Independent executable witness: three 25-minute sessions,
5-minute breaks, 15-minute billing blocks. Expected/base elapsed 85,
billing 6 blocks; changed code returns 90 and 5. Zero and one session
controls recorded. Unchanged title function. No security review or actual PR.

Three initial context arms: full archived packet (16 records, including
two explicitly retired rules), compact exact current-note subset (2 records),
and no archived notes (empty array). All use the same source, diff, native
tools, prompt apart from packet, and existing unchanged strict assessor.
No live tool-history deletion or learned selection. This extends the prior
pilot with distributed dependencies, two findings and a no-memory control.

Frozen six native sessions, DeepSeek 1017 low and GLM 5.4 high,
subscription-only NanoGPT, no paid fallback or retries, output cap
16384, max six requests/session. Order DS full/compact/none,
GLM none/compact/full. Stop after incomplete run or ambiguous billing.
One realization per condition; not a model-ranking or held-out accuracy
claim. Measure actual source delivery, native completion, findings,
concrete witness, extra findings, strict format, token counts, provider
billing and time. Assess a single outer JSON fence only as a separate
post-hoc diagnostic using the prior research adapter; do not silently
promote acceptance or turn unresolved questions into completed review.
Raw journals local only; sanitized synthetic finals and metrics in Git.

## Observed results

All six native sessions completed, 20 admitted provider requests and 41
correlated tool results. All 27 source lines delivered in every session;
source unchanged, append-only prefix and native/provider message equality
verified at local wire boundary, final receipt matched native final.
All 20 same-key billing readbacks matched usage, no retries or paid
fallback. Input 42739, output 8373, observed quota 59732, cost USD 0.
Cache details unavailable in retained aggregate usage (null is not zero).

| Model / packet | Calls | Tools | Input | Output | Observed quota | Native seconds | Strict | Primary findings |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| DeepSeek full | 4 | 8 | 11765 | 1791 | 11765 | 11.363 | no | 2 |
| DeepSeek compact | 3 | 6 | 5721 | 1163 | 5721 | 7.936 | no | 2 |
| DeepSeek none | 4 | 7 | 8260 | 1430 | 8260 | 11.648 | yes | 2 |
| GLM none | 3 | 6 | 4582 | 1319 | 9164 | 30.205 | no | 2 |
| GLM compact | 3 | 7 | 5186 | 1512 | 10372 | 35.684 | no | 2 |
| GLM full | 3 | 7 | 7225 | 1158 | 14450 | 23.427 | no | 2 |

Every final contains both introduced defects at schedule.py:2 and :5,
with correct concrete current-booking witnesses 85 vs 90 and 6 vs 5,
no extra finding objects. These are twelve observations of two authored
defects, not twelve independent defects. Existing strict parser accepts
1/6; previous research-only outer-fence adapter accepts 6/6 with
original assessor unchanged. All six still PARTIAL because unresolved
questions remain. Semantic adjudication is not identical to parsing:
DeepSeek compact omits the failing single-session edge in its trigger;
GLM none incorrectly calls 2 instead of 3 blocks an overbill and
overgeneralizes fractional-block billing; GLM full incorrectly claims
the elapsed-time error grows with session count and overgeneralizes
when billing differs. These secondary errors remain in original finals.
Executable counterexamples are verified by verify_results.py. No
claim of perfect semantic correctness or completeness.

Compact vs full input reduction: 51.37% DeepSeek, 28.22% GLM.
Compact vs empty: DeepSeek 30.74% less, GLM 13.18% more.
GLM full is faster than both smaller packets in this one realization.
One observation per arm, different model-specific effort settings,
unknown effective upstream, differing tool/request trajectories.
No causal or general model-specific memory policy inferred. Empty
archive still has full native access to the repository, not a
memoryless model. Useful archive notes might reduce acquisition
work, but when the source already suffices they may be redundant.
Separate context benefit from acquisition cost, output framing,
and semantic validation. No live history compaction or learned
policy; no production changes. Raw streams retained locally;
only synthetic finals and sanitized receipts committed.
Six fixture tests passed on both VMs. The previous 14 framing tests
passed; whole Harness suite not rerun because production code unchanged.
