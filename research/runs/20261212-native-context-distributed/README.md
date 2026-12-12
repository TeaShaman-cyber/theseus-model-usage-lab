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
