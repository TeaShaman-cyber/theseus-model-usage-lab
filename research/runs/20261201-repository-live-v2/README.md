# Repository-review follow-up: spend and continuity (#30)

The real first session stopped after 12 successful provider calls because
the supervisor's chosen call-count guard rejected call 13 locally.
Provider estimates totaled USD 0.00903015512. No final review. Replace
that quota with an explicit estimated-USD admission threshold, preserving
the same read-only tool access and per-response profile. This is NOT a
hard billing cap: the admitted next call can cross the threshold, and
missing or incomplete cost evidence prevents further admission.
The amount is required at launch (sixth argument, e.g. 0.01 for mock);
no new paid session is authorized here.

The supervisor now retains native session state and the public snapshot
at a stable owner-controlled path recorded in workspace.json. On normal
exit it seals the workspace mode 0700. Retain until review reconciliation
or explicit cleanup; do not delete incomplete sessions. The existing
keyless native control proves continuation after a local spend stop
within the same relay process and session ID, retaining evidence and
prior reasoning. Independent cross-process resume from retained state
is not yet verified; never auto-relaunch a consumed attempt.

## Final real repository-review result (2026-12-01)

Full original public 1f916-client snapshot at 9886e90. Native DSH rc.5,
DeepInfra 1017, low reasoning, explicit per-call cap65536, native
read/grep/glob, no finding or request-count quota. One estimated-USD
admission threshold .05 for the session, not a hard billing cap. Initial
run at 79b9bad had fourteen complete provider responses. The last three
proposed glob operations outside the repository were rejected by our
read-only scope guard; native reported a transport error, not provider
failure. No external files were read by those proposals. Native state
retained. A deliberate continuation at baceba7 with repository-root
clarification preserved the exact previous non-system message prefix,
same native session ID, and original per-turn dispatch custody, including
the rejected-response cost. Six new requests, no duplicate dispatch.

Final native exit0, provider stop/DONE, validated exact source anchors
and terminal receipt; coverage PARTIAL (target 306/306 lines delivered,
unresolved questions remain), not a CLEAN verdict. 20 HTTP200/DONE
provider exchanges overall, 38 native tool results and three rejected
out-of-scope proposals. 19 files with verified read evidence. 484.211s
active execution across both invocations, excluding interruption between
them. Estimated USD 0.02354518992; actual debit UNKNOWN. Input 999500
tokens, cached 944768 (94.524%); output 52394 including reasoning 49390.
These are cumulative usage, not model context-window size. Long reasoning
is normal and not an error metric. Largest request 367351 bytes.
Both observability stores independently returned all 64 observations
across six traces. Raw wire and session state stay owner-private.

Two findings, both observed behavior independently reproduced on both VMs
with network disabled:
- 304 plus no-store leaves cached data reusable, both normal and HTTPError
  paths; explicit caller-validator branch returns NOT_MODIFIED without
  a body but leaves the older stored entry. New observed finding relative
  to the preceding closed-packet arms. The project's broad no-store
  requirement supports concern; the exact proposed fail-closed remedy and
  RFC scope are not established by this witness alone.
- Repeated Cache-Control fields: private then no-store stores the body;
  reversing order yields NO_STORE, single private stores. Repeated
  previously verified defect, clear violation of the project's no-store
  storage contract. Seven scenarios recorded in final-witness.json.
Three explicit unresolved questions retained, not counted as bugs.
Known later PR50 ETag target family again absent from reported findings
(four previously replayed old-fail/fixed-pass assertions); this is not
a direct comparison to a Codex review on this exact revision, nor evidence
that the later policy was wholly specified at the old revision.

November workload census (read-only GitHub, UTC Nov1-Dec1, all 53 owned
repos): 749 PR summary comments, 713 current completed and 36 failed,
290 formal review records, 493 inline comments; deduplicated 912 observed
PR/head pairs from formal reviews and completed summaries. Mutable
summaries lose historical runs; this is a lower-information workload
estimate, not exact review invocation count or quota. At the final
single-review measured estimate, 912 * .02354518992 = $21.4732 monthly
incremental API spend, plus existing $20 Plus and any infrastructure.
Not an estimate of actual future mean cost; the final review was one
selected case with one explicit interruption/recovery.

Disposition: complete this investigation iteration with useful negative
evidence. Native repository exploration and cross-process session
continuation work; standalone replacement of bundled Codex Bot is NOT
demonstrated economically or in review quality. No held-out matched
A/B/C dataset or GitHub-hosted live provider execution established.
Do not promote as a production reviewer or modify existing QA. No
further paid run requested by this archive. Retain the native tools,
transport, and experimental receipts for future separately justified
reuse; no new infrastructure expansion required by this conclusion.
