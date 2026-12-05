# Review policy: observed calibration and proposed controls (#30)

2026-12-01. This note does not change the live protocol or promote the
reviewer. Source inspection at exact revisions; no third-party code copied.

**Model-specific prerequisite:** [MODEL-SPEC.md](MODEL-SPEC.md). High reasoning share is not a failure metric; do not shorten thinking solely because it dominates completion tokens.

## Repository review profile (experimental, 2026-12-01)

The owner's Hermes observation motivates this profile: long reasoning is
normal, but a model may conclude before gathering sufficient evidence.
Closed-packet controls below are historical experiments, not restrictions
on the working reviewer.

Use native read, grep and glob to inspect the target, callers, producers,
tests and contracts at the reviewed revision. No finding-count quota.
Report unresolved questions alongside findings. Exact source anchors
and independent semantic adjudication are distinct from source delivery.
A successful native final event does not establish coverage. Count
correlated read results in model-facing history, not tool calls alone.
`TARGET_READ` means the declared target lines were observed, NOT that
dependencies were exhaustively inspected or the code is correct.
Retain useful findings even when coverage is partial.

When target evidence is missing, a specific continuation can use the
same native session ID. This is a new deliberate model turn, not a
network retry; do not loop merely to meet a call quota. Preserve
reasoning and previous tool results. The output cap is an explicit
experiment parameter within the provider range, not a fixed model
policy; the native context is set to the documented 1048576 tokens.
The current control uses 65536 output tokens and low effort only to
match the previously observed configuration. No model quality claim
from scripted responses.

Source: repository_review.py; native control: repository_review_keyless.py.
The repository-specific relay (repository_relay.py) accepts and captures
up to 32 MiB of request bytes, instead of the legacy 64 KiB. It uses
the existing buffered transport, response clocks and private capture.
The same bound covers individual SSE lines; response and final capture
are bounded at 32 MiB. These are resource safety bounds, not tokenizer
limits or evidence of full 1M-token provider compatibility. Each turn
has a private directory keyed by the canonical message history, and
records the exact outgoing request before dispatch. Repeated identical
history in the same retained directory is refused; changed history is
not proof of a new logical turn after crash. No automatic replay.
Native controls preserve 254625 synthetic reasoning characters and
real read/search results across six exchanges. No paid multi-turn
execution or semantic quality claim is implied by this control.

## Practical review path (2026-12-04)

Return to the native standalone reviewer. Start with the exact base/head
Git diff and the verified head snapshot; let native read/grep/glob gather
additional source, contracts and tests as needed. Do not require a separate
LLM, a bespoke structural projection, a new index or the Nemotron laboratory
pipeline. Prior structural-context experiments are evidence, not mandatory
runtime stages. Preserve missing-evidence reporting, anchored findings,
existing transport/cost admission and independent deterministic QA.

`revision_task` is a small trusted-supervisor helper: it checks full commit
IDs, obtains native Git diff without external diff/text conversion, rejects
empty or oversized diff rather than silently truncating, and supplies the
exact base/head in the assignment. The caller chooses the intended PR base,
verifies the corresponding head snapshot and provides an explicit byte
budget. The byte check bounds the accepted prompt, not Git's allocation
during diff generation; large/binary changes and complete PR coverage remain
separate concerns. The native keyless fixture checks that the assignment
reaches the model-facing request unchanged; it does not measure live-model
quality. No paid invocation, deployment or new QA authority.

## Observed calibration profile

At df5e44870914d4187aaf258c114f1f9dfadefa7d, mandatory_context.py asks for
concrete correctness findings in the target file, examination of supplied
related excerpts and counterevidence, original line and exact quotation.
JSON BUG or UNKNOWN, maximum three findings, each line/quote/trigger/
expected/observed. UNKNOWN has no findings. The anchor gate checks exact
source coordinates and nonempty fields, not semantic validity; independent
witness replay adjudicates findings. Missing coverage cannot justify CLEAN.
No explicit severity, confidence, domain lens, priority floor, exhaustive
search instruction or independent publication threshold. No tools in the
current mandatory packet arm. The broader PR diff review and earlier
single-invariant calibration are distinct task contracts.

At this historical checkpoint the live reasoning setting was: low, provider max_tokens omitted, native
cap 65536, finite stream/process bounds, one request, zero retries.
These are execution controls, not review scope or severity.

## Previously studied implementations

- Mira at 3070ce1809af1038aaa85e4d6dbdb79e4c543758:
  src/mira/config.py FilterConfig defaults confidence_threshold 0.7,
  category_confidence_thresholds {}, max_comments 5, min_severity nitpick.
  ReviewConfig agentic_max_hops 10, focus_only_on_problems false,
  second_look false. The review.jinja2 template directs concrete actionable
  findings on changed lines, avoids trivial style, distinguishes certainty
  from impact and has no prompt-level comment quota. The separate comment
  cap is a configuration/output control. Source comments describe the
  optional second look improving recall at a precision/time cost in their
  small sample; not an independently replicated result.
- dsh-review-kit at d65779b2f07e81787229f18749e6340abc15e011:
  lib/config.js and lib/lenses.js define correctness, lifecycle, contract,
  security; critical/major/minor; depth full/quick, maxFindings 8,
  maxCandidatesPerLens 6, finderEffort high, verifierEffort max,
  verifiersPerFinding 1. Distinct scopes are not personality prompts.
  lib/prompt.js scales expected tool calls by scope. License unresolved;
  use concepts only, not implementation.
- MichengAI/dsh-code-review at f3c5235903e2c2ac622b006ab2ddd46b03b4ce8f:
  src/prompt.ts loads assets/codex/review/rubric.md. The bundled rubric
  distinguishes P0 urgent universal blocker, P1 urgent next cycle,
  P2 normal eventual fix, P3 low; prioritizes discrete actionable newly
  introduced defects, changed-line anchors, confidence, and all qualifying
  findings rather than stopping at the first. This is that project's
  bundled rubric, not proof of the current hosted Codex bot internals.

## Proposed next comparison (not installed)

Keep the original calibration unchanged as control. Separate discovery
scope (concrete defects, no style trivia), reporting floor (candidate
P0–P2), blocking gate (existing project-specific P0/P1/blocker rule),
confidence/evidence status, and resource limits. Do not equate P2 with
low confidence, or a confident claim with independent proof. Preserve
verified P3 candidates in research receipts without making them blockers.
Search the assigned scope for every qualifying finding; if a finite
output or coverage bound is reached, declare partial rather than imply
exhaustiveness. Include origin introduced/preexisting/unknown for diff
review only after base/head evidence is available. Preserve UNKNOWN.

First test a single explicit review rubric on the same packet and provider
settings, not simultaneous new subagents, scoring models, or graph changes.
Evaluate independently confirmed findings, missed targets, false positives,
coverage and cost. No paid call or policy authority change in this note.

## NanoGPT subscription provider transfer (2026-12-05)

The direct-API #34 comparison is preflight, not the native reviewer benchmark.
The #30 repository relay now accepts an explicit `provider="nanogpt"` for
DeepSeek V4.1 Flash 1017. Existing DeepInfra defaults are unchanged. The native
model identity, read/grep/glob loop, exact diff and head snapshot, path policy,
message history, per-turn custody and telemetry remain in use. The relay maps
the model to `deepseek/deepseek-v4.1-flash-1017:thinking` and uses the existing
credential-injecting exe.dev proxy, with explicit low reasoning effort.
Authenticated subscription-only billing, available quota, disabled balance
spending and disabled overage are required before each native model turn.
Stop on any prior incomplete stream or nonzero reported cost; unknown usage
is reported separately, not treated as zero. Never automatically retry or
select a paid alternative.

The initial transfer uses the historical public PR #259 exact base/head
and 301 text blobs. Use a 65536 output cap, 1800s body/1920s total network
windows and 1950s native idle timeout, aligned with the recovery experiment
rather than the inadequate 240s preflight cap. The existing session and
service limits (7350s and 7500s) remain separate. The model's actual effort
mapping and serving implementation are not established as equal to DeepInfra.
No production promotion or second reviewer architecture is implied.

### NanoGPT reasoning-history field compatibility

The 2026-12-05 audit found a specific mismatch: NanoGPT returned
`reasoning` deltas, native DSH preserved them under that name, but the
official DeepSeek 1017 encoder reads `reasoning_content`. Across all 35
usage-bearing historical turns, the reported input count matched the
reference encoding that ignores `reasoning` exactly. A synthetic live
control reproduced missing versus recalled history under the two names.
See `../runs/20261205-nanogpt-encoding-audit/README.md`.

Normalize the assistant field at the NanoGPT provider boundary only.
Preserve the exact text and all other message fields; reject conflicting
aliases rather than silently choose one. Continue to retain native and
provider wire identities separately. Do not use the incomplete original
run as evidence of intrinsic model quality, or claim the mapping explains
all latency or backend variation.

### Explicit transport retry candidate (2026-12-05, #30)

Strict one-shot admission remains the default. Owner authorized a separate
subscription research profile with at most three internal retries of a single
logical turn. The existing relay keeps the exclusive history reservation.
Only a fully buffered, validated response is delivered to DSH. A partial
provider body with IncompleteRead or clean EOF before DONE can be retried on a
fresh connection, after 1/2/4s delays and fresh authenticated subscription
admission. The outgoing request bytes are unchanged. Each physical attempt
retains its own request, dispatch marker, response, terminal and summary;
the selected terminal attempt is linked into the ordinary logical receipt.
Failed partial tool proposals are never dispatched or counted as native calls.
No paid fallback, retry of parser/tool-policy/custody/downstream failure,
or automatic replay of a consumed logical turn. Unknown attempt usage is
not zero. Logical and physical attempt counts are separated in telemetry.
The existing session/service deadlines still bound the run.
HTTP 429/5xx, other exception classes and crash/session resumption are
not yet qualified by this candidate. No production promotion implied.

### Final-output repair candidate (owner-approved, #30)

Keep original strict assessment unchanged. The opt-in final-output
supervisor first tries plain JSON, then exactly one unambiguous fenced
JSON block without competing objects/fences. It records normalization,
never alters source quotes or accepts duplicate keys. A recoverable
format/schema/anchor failure receives one narrowly scoped correction
message in the same native session, after verified successful native
completion, source integrity, tool correlation and wire custody. A
second invalid answer remains INCOMPLETE. Preserve both original and
corrected provider/native answers and account for all requests. This is
not transport replay, a new review or missing-source continuation.
Do not relax permissions or interpret PARTIAL as CLEAN.

First qualify the common helper and pinned native DSH on all three
model profiles with scripted success, invalid correction and
normalization-only controls. Live protocol challenge uses a small
public arithmetic fixture and deliberately requests a shortened quote
in the first answer; it is not a measure of spontaneous format errors
or comparative full-PR review quality. Sequential subscription-only
runs; same output cap and model-specific effort profiles, eight logical
requests maximum on this tiny fixture, at most one correction, unchanged
transport retry policy and total native deadline. Historical experiments
and original receipts are immutable. No production promotion.
