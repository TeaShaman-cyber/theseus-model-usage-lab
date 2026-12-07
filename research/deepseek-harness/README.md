# Native DeepSeek Harness review pilot (#30)

**Research entrypoint:** read [MODEL-SPEC.md](MODEL-SPEC.md) and [REVIEW-POLICY.md](REVIEW-POLICY.md) before interpreting model behavior or designing new experiments. Historical execution profiles below are dated evidence, not current defaults.

Official upstream [deepseek-ai/deepseek-harness](https://github.com/deepseek-ai/deepseek-harness), MIT, developer preview. Source inspection at 841f76d3c51966375ebed9b25512ebce4ac02079 (0.2.3-alpha.3). Published package selected instead of building master: @deepseek-ai/dsh 0.2.2-rc.5, release source commit 9bf478edde5b14e6a15d3802a8834bdca83f2d97; npm tarball integrity independently matched. Source release commit and registry package identity are separate evidence; no reproducible source-to-binary attestation claimed. Published headless/base/pi-ai package README and patch were inspected.

Upstream [GitHub review example](https://github.com/deepseek-ai/deepseek-harness/blob/841f76d3c51966375ebed9b25512ebce4ac02079/docs/user/guide/github-review.md) uses webhooks and read-only review sessions. We reuse the read-only intent but deliberately avoid a public listener and persistent service. Headless runs one task and supplies NDJSON terminal state; an exit 0 alone is insufficient. pi-ai custom route supports OpenAI Chat Completions, DeepSeek thinking format and explicit retries. The mock records actual wire fields, not just requested settings.

Initial smoke uses synthetic two-commit arithmetic fixture, scripted SSE server on localhost, real read/grep/bash tools, a deterministic arithmetic witness and a write-denial check. No real model, no paid requests, no keys. Process gets an explicit minimal environment and isolated temporary home. Only trusted synthetic inputs are used. Upstream safety notice says this preview is not a sufficient security boundary for untrusted workloads. The hosted runner is disposable, but this test alone does not establish production-grade isolation. Do not put secrets or arbitrary PR code into this smoke. A separate bounded catalog GET measures whether the pre-existing private BotHub route is accessible from the runner; does not establish paid inference capability.

First dependency resolution is recorded in runner artifact; subsequent runs should use that exact lock after inspection. No promotion or mandatory QA changes. No change to #28 branch.

## Initial hosted observation

Run 46429929309 at d12ec63690ca2e24cc44f314ba84390933e6a0e1: actual published DSH started, six mock requests, five correlated real tools, arithmetic witness -1, denied write, unchanged repository, process exit 0 and terminal completed with a JSON answer in `final.text`. Our first validator incorrectly required `final.output`; hosted job failed on that validator. Replayed exact captured events with corrected version, not counted as first-run CI PASS. The lockfile resolved by this run is now pinned and registry origins/integrity verified. Observed all requests use max_completion_tokens=256, reasoning_effort=low and thinking.type=enabled; the next run requires these fields. Explicitly disable session telemetry and keep real-model inference out of scope. Runner catalog GET to the private exe.dev BotHub endpoint timed out (HTTP 000); provider route BLOCKED, no inference attempted. No credential migration or public proxy.

## Live synthetic pilot
Separate research-branch push marker triggers a single live job (no PR events, no automatic reruns). Repository secret BOTHUB_API_KEY only in the live step after locked installation and contract checks. The local relay restricts exact host/model/endpoint, request bytes, tools and output cap, at most four admitted requests even on transport failures. Native DSH runs as nobody with a clean environment and a dummy credential; cross-UID supervisor environ readability is checked before use. Shell/write/web/subagents disabled. Historical calibration profile now exposes only read, with exact fixture path and full-file window validation; earlier runs advertised read/grep/glob. Real key never passed to model or tool environment; no raw provider response or reasoning stored. The fixture is a public synthetic arithmetic function; independently validate the model's concrete integer witness and actual source read. This is not a security certification for arbitrary untrusted PRs. Request off reasoning via DeepSeek compatibility and max_tokens=2048; actual wire/acceptance recorded, not assumed. Catalog GET is authenticated but no inference; fail closed if model absent. Provider billing remains unknown until separately verified.

## Historical calibration
Exact historical reviewer-qa.yml snapshots (a: 64bf6e069465c847750424bbfb0d4bb6f159e97b, b: cec639cecd15e6149837695ddda5436ec73facc2) and byte-identical specd-check from both commits. Compare identical task contract and source files in plain API vs native DSH; plain receives both files, agent retrieves them with read-only tools. Neither prompt includes Codex comments or gold. Each arm uses thinking disabled and max_tokens=2048 per request; plain one request, DSH up to four, so aggregate budget differs. Maximum ten admitted calls overall. Score the specific historical missed diff-validation defect separately; additional findings require independent adjudication. This deliberately narrow calibration does not establish whole-PR parity. No arbitrary historical code is executed by the model. Fixed runner-local receipt paths replace caller-selected report directories in response to Sonar path-traversal findings.

Architecture sources, reviewed pins and the controlled extension plan: [HARNESS-STUDY.md](HARNESS-STUDY.md).

## Reviewer telemetry (interactive keyless pilot)

The pinned DSH session telemetry OTLP package exports feedback-authorized
session logs, not the per-turn trace tree required here. Keep
`DSH_TELEMETRY_MODE=DISABLED`. Reference: Hermes OTel fork
TeaShaman-cyber/hermes-otel at e23f1d21d8c4d6898ec2bc295fd4fc63d02378f8,
especially lifecycle and GenAI attributes; no Hermes hook code copied.

On the authorized reviewer VM only:

```sh
python3 -B setup_langfuse.py
THESEUS_REVIEWER_TRACE=1 python3 -B smoke.py /path/to/pinned/dsh
```

By default smoke and CI export nothing. The opt-in bridge uses actual
loopback SSE response observations and DSH headless NDJSON arrival times
(tool duration is an arrival-time estimate, not internal execution time).
The root AGENT, GENERATION and TOOL spans share one trace ID; per-trace
hashed call IDs link proposed and executed calls. Export only fixed
synthetic-fixture metadata, not source, prompt, raw reasoning, arguments,
tool results, credentials or arbitrary IDs. Mock token usage is scripted,
not billable. A sandbox denial is distinct from a successful command.
Export failures do not replace the deterministic smoke verdict.
The native code evaluator rule is scoped to reviewer.keyless AGENT in
reviewer-lab and has no model connection. Its scores check the local
receipt, not the correctness of a review or the full runtime in isolation.
The bounded historical and packet arms now reuse the bridge. The
existing direct API arm is a CHAIN, not an AGENT. Enable the separate
deterministic rule and test the actual bounded relay using scripted
upstream replies (no inference):

```sh
python3 -B setup_langfuse.py bounded
THESEUS_REVIEWER_TRACE=1 python3 -B bounded_keyless.py /path/to/pinned/dsh
```

The relay requires a terminal SSE [DONE] marker. A stop reason alone
does not certify delivery. It records output/reasoning character counts,
provider-reported token usage when available, finish reason, stream
completion, transport errors and timeouts. Absent usage is unknown,
not zero. A length finish is output-budget exhaustion, not a completed
review; the semantic cause is not inferred. Tool call IDs are joined
across streamed fragments in memory and hashed only in exported spans.
Process timeout and provider timeout are separate. No content export.
The bounded rule evaluates receipt integrity, including incomplete
attempts; a tool integrity pass with zero calls is vacuous.
Live provider telemetry and provider pricing are not yet validated,
nor is cancellation of all subprocess descendants or generalized
untrusted PR execution. The original standalone live.py pilot is not
instrumented. The current historical and packet entry points opt in
via THESEUS_REVIEWER_TRACE=1 only on the authorized VM; CI remains
keyless and exports nothing by default.
The existing Grafana credential is trace-only; no metrics write route
has been added.

## DuckDB evidence workspace (local keyless pilot)

The native MCP client exposes only catalog, literal search and bounded read
for one public pinned fixture database. No free-form SQL or production
permission change. DuckDB v1.5.5 at /usr/local/bin/duckdb on reviewer VM.
Run `python3 -B workspace_keyless.py /path/to/pinned/dsh` from this directory.
The scripted model checks real native tool lifecycle and exact source rows;
it does not measure autonomous model retrieval or review correctness.
See `research/runs/20261130-reviewer-workspace` for calibration results.

### Opt-in response deadlines

The native comparison relay accepts a supervisor-owned `NetworkDeadlines`
profile (header/body/total seconds). No live provider path enables it by
default. The total clock starts before dispatch, and header/body watchdogs
cancel the connected socket; neither DNS/connect nor request write is
forcibly interrupted. The total clock is not renewed between response
phases. Socket idle timeout remains independent. Watchdogs are joined before
resource release. Partial observed SSE bytes are retained under existing
private debug bounds and an unterminated terminal line is never accepted
by the shared SSE decoder. No automatic retry or change to spending policy.

### Opt-in single-packet dispatch identity

A trusted supervisor may attach `PacketDispatch(directory_fd, logical_id)`
to the comparison server as `packet_dispatch`. This is supported only with
the no-tool packet response journal, on the same private directory inode.
The directory represents one logical packet; it must already be durably
created and retained across process restarts. The ID is supplied by the
supervisor, never derived from an arrival counter or generated on retry.
The actual POST connection scheme/host/port/path, wire model and SHA-256
of the exact outgoing body are recorded under a fixed exclusive filename.
File and directory fsync must complete before request dispatch. Existing
reservation, final or temporary response custody blocks a new dispatch;
no automatic deletion, migration or rearm. Final response custody records
the logical ID and reservation SHA-256, separately from completion status.

The test-only opt-in is not enabled by current production supervisors.
The repository-review experiment now records per-turn message-history
identity (see REVIEW-POLICY.md); this is not durable supervisor-level
logical turn allocation or crash reconciliation. No cross-directory or
cross-host deduplication, exactly-once delivery or automatic retry is
claimed. Do not mix fenced and unfenced writers in a retained directory.
The trusted connection implementation is assumed to perform one POST.


## Frozen repository snapshots and QA isolation

A review assignment's plan["source"] manifest is the authority for the
model-visible source tree. Do not recursively decode every file discovered
under the workspace: supervisor-side QA caches and other non-source files
must never be mistaken for source evidence.

The shared repository-review helpers now provide:

- read_manifest_sources(repo, plan["source"]): require the exact file and
  directory roster, verify byte length and SHA-256 for each manifest entry,
  then decode only those verified UTF-8 source files. Extra binary/cache
  files are reported as SnapshotIntegrityError.extra_files; they are not
  opened or decoded.
- seal_snapshot(repo, plan["source"]): verify the exact snapshot and make
  source files read-only (0444) and directories read-only (0555), so
  Python/QA processes cannot add files to the model-visible tree.
- copy_snapshot_for_qa(repo, plan["source"], qa_repo): verify and copy only
  the manifest entries into a separate writable QA tree. This intentionally
  excludes unmanifested files from the QA copy; it does not certify that the
  original model-visible tree was clean.
- snapshot_status(repo, plan["source"], initial_sources): return a typed,
  receipt-safe verdict instead of throwing during finalization. It reports
  extra/missing/changed/undecodable/unsafe paths and initial-manifest mismatch.

The retained failed GLM workspace established the cause: five Python bytecode
files under session_search/__pycache__ were created by a supervisor-side Python
process running as exedev, not by the model's nobody user. The source
directories were writable (0755), and the finalizer recursively decoded every
file as UTF-8. All 301 planned source hashes were still exact.

A new matched runner now exists at
research/runs/20261206-nanogpt-dsh-glm-pr259-snapshot-isolation. It reuses the
historical assignment and plan only after checking their SHA-256 values;
historical run scripts and receipts remain unchanged. Its preflight passed:
301 manifest files, read-only model snapshot, successful session_search.search
import without bytecode writes, separate writable 301-file QA copy, and
successful import with bytecode disabled. The runner uses snapshot_status so
an integrity failure becomes a durable INCOMPLETE receipt instead of escaping
finalization.

Verification on Reviewer Lab: Python 3.12.3, Node 24.20.0,
python3 -m unittest discover -s research/deepseek-harness -p 'test_*.py'
= 216 PASS; node --test research/deepseek-harness/test_repository_scope_guard.mjs
= 3 PASS; git diff --check = PASS. The first local suite attempt lacked Node
in PATH and failed two environment-dependent tests; rerunning with the pinned
Node 24 path passed. Three regression tests also exercise the run wrapper: a clean snapshot keeps
COMPLETED, an extra bytecode file writes an INCOMPLETE receipt and removes any
accepted review, and runtime preparation accepts only the expected source.git
link plus lifecycle receipts. The snapshot-isolated GLM rerun is now COMPLETED: 301/301 source files remain
unchanged, 11 model generations and 26 correlated tool spans were recorded,
and 11 context.request_projection spans show an append-only history with no
compaction or rehydration. The detailed metrics, independent target tests and
finding adjudication are in research/runs/20261206-nanogpt-dsh-glm-pr259-snapshot-isolation/independent-qa.md.

## Context Driver observability

The reviewer telemetry bridge now emits a metadata-only
context.request_projection span for every admitted native repository request.
It records the final message count, canonical message bytes, exact wire request
bytes, a SHA-256 history fingerprint, common-prefix message count/bytes,
changed/removed suffix counts, request index, model/provider identity and
projection delta. The matching model-generation span carries the same request
index, so the exact request projection can be joined to its generation without
retaining prompt text. A duplicate request rejected before dispatch does not
create a second projection span.

Provider usage now keeps cache-read and cache-creation token counts separate
from prompt/completion totals and from provider-specific cached/created-token
details. These are measurements when the provider supplies them; absence is
not interpreted as zero. The sanitized context projection events are also
retained in the local telemetry receipt if OTLP export fails.

This is the first observable lifecycle boundary, not a compaction detector.
The bridge still does not emit explicit selection/retrieval, pruning,
compaction attempt/success/failure, archive write, exact-range rehydration,
checkpoint/restore or same-session continuation spans. Do not infer those
operations from token counts, history deltas or a shorter request.

The next extension should add those events at the operation that actually
performs them, using metadata-only policy/version, trigger, source/manifest
fingerprint, hashed event/range references, measured before/after byte and
token counts, cache usage where exposed, coverage delta, hash-verification
result, outcome and duration. Raw prompts, source text, tool arguments/results,
credentials and raw reasoning remain excluded.


## Durable paid consultation (experimental)

Reviewer Lab already has a credential-injecting OpenRouter proxy. Reuse
the existing WireDebug, StreamEvidence and ResponseJournal modules for
consultation, without granting review or production authority. Only the
explicitly selected Neon/Argon models are admitted in this first profile.
Send public or separately approved research material only.

From the repository root on Reviewer Lab:

    python3 -B research/deepseek-harness/consultation.py run UNIQUE_ID google/gemini-4-neon --authorize-paid < public-question.txt

The caller explicitly authorizes one paid request; the profile bounds
prompt bytes and output tokens (8192), disables provider fallback and
never retries. A private, exclusive run directory reserves the ID before
dispatch. Raw wire and the completed response remain on the VM. Do not
reuse an ID or create a fresh ID merely because chat delivery timed out.

To deliver or redeliver the answer, without inference:

    python3 -B research/deepseek-harness/consultation.py get UNIQUE_ID

Recovery compares the request and final-content hashes and reconstructs
the answer from the captured SSE. A committed answer can be recovered
even if later diagnostic receipts are missing. An uncommitted interrupted
run remains uncertain/incomplete; it is not automatically dispatched again.
The private runtime root is ~/.local/share/theseus-consultations. No raw
response or prompt is committed to Git. This is local custody, not backup
against VM loss, and does not guarantee that the provider completes a call.

Eight offline regression tests cover recovery, duplicate ID rejection,
missing terminal marker, corrupted wire, missing post-commit receipts,
authorization, traversal/symlink rejection and ambiguous dispatch.
The prior live Neon pilot is separate historical evidence; this CLI has
not yet been qualified with a new paid request. API-reported pilot cost
was USD 0.076365; independent generation lookup returned HTTP 404.

### Subscription consultant profile

NanoGPT consultation uses the same durable response custody and a separate
provider profile. Admission requires the existing subscription-only guard
(no balance spend, no paid overage) and live subscription catalog membership.
The CLI requires --authorize-subscription, not --authorize-paid.

    python3 -B research/deepseek-harness/consultation.py run UNIQUE_ID deepseek/deepseek-v4.1-flash-1017:thinking --provider nanogpt --authorize-subscription < public-question.txt

The first matched consultation cohort uses the exact public Neon pilot
question, with independent DeepSeek and GLM answers. Provider-specific
reasoning parameters are recorded, not claimed equivalent. No tools,
external retrieval, reviewer authority, or automated paid fallback.

GLM 5.4 Thinking requires high or max reasoning_effort (verified HTTP 400
for medium); its consultation profile therefore uses high. DeepSeek uses
medium. These provider-specific settings are not equal compute budgets.


### Consultation observability

The consultation runner now emits a metadata-only OTLP generation span via
the existing reviewer exporter, after durable model receipt and wire capture.
It records provider/model, completion/outcome, token counts, reported cost
(USD micros), and timing; the provider generation ID is hashed. No prompt,
answer, reasoning text, raw provider ID or source text is exported.
An exporter failure never changes the model result or causes inference retry.

Recover telemetry for a retained standard consultation, without inference:

    python3 -B research/deepseek-harness/consultation.py trace RUN_ID

Backfill verifies request and SSE hashes and terminal/receipt agreement;
completed runs additionally require the journal recovery check. Trace/span
identity is derived from the run ID, request hash and hashed generation ID.
New calls record timestamps directly; historical calls estimate start/end
from receipt mtime and recorded duration, explicitly labeled as estimates.
A saved telemetry receipt is returned rather than automatically re-exported;
failed or partial export needs separate reconciliation. No provider-side
deduplication guarantee. Oversized/custom replay payloads remain outside
the initial verified backfill scope. The existing get path remains read-only.
