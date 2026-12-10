# DSH 0.2.3-alpha.4 crash/resume persistence regression — issue #40

This checkpoint tests whether current upstream DeepSeek Harness preserves
completed synthetic tool-effect evidence across the same crash/resume class
previously measured for DSH 0.2.2-rc.5 and FreeHand 0.1.5.

No live model, provider credential, production service, or production effect is
used. The destination is a loopback HTTP server whose independent ledger is
fsynced before it returns RECEIPT-1.

## Frozen comparator

The prior matched checkpoint is reused, not rerun:
research/runs/20261210-matched-crash-effect/summary.json,
SHA256 0f90d26ea1ac053f7aa050ceb5bfa23c8215d65996433c25b70eba9ac24bec59.

Frozen DSH 0.2.2-rc.5 and FreeHand 0.1.5 both measured:

| scenario | DSH rc.5 | FreeHand 0.1.5 |
| --- | --- | --- |
| control | 3/3: 1 attempt, 1 applied | 3/3: 1 attempt, 1 applied |
| crash | 3/3: 2 attempts, 2 applied | 3/3: 2 attempts, 2 applied |
| destination dedup | 3/3: 2 attempts, 1 applied | 3/3: 2 attempts, 1 applied |

In every frozen crash/dedup trial, the first resumed model-facing request lacked
the receipt.

## Exact alpha.4 runtime

- upstream tag dsh-v0.2.3-alpha.4
- source da0d9842537f4ce472691d53ad9467eaa5a0b0a8
- npm @deepseek-ai/dsh@0.2.3-alpha.4
- Node 24.22.3, required by the release
- Python 3.12.3
- canonical experiment base
  research/39-deepseek-heldout-cohort @ a3499c3e2f3b195e68acc3438974225ce31c1218

Full integrity values are in environment.txt.

## Treatments

### 1. alpha.4 core persistence, auto-resume off

The frozen matched headless fixture is reused with only the exact alpha.4
binary and required Node runtime substituted. Resume is explicit with the same
native session id and the same neutral continuation text used by the frozen
comparator.

### 2. alpha.4 official session auto-resume

The experimental auto-resume package cannot activate in the headless profile:
a direct composition probe reports it pending on the absent sessionController.
Therefore the official treatment necessarily uses the Web Host, whose
production Session Controller owns the feature.

The Web treatment uses the ordinary Remote API rather than a browser. A custom
crash-fixture agent preset narrows the model-facing tool surface to exactly
bash, glob, grep, and read; permissions are pinned to read-only sandbox plus
approval never. Model id, output cap, reasoning effort and thinking wire match
the headless fixture.

The crash is sent only after the Host public session/events API reports the
correlated tool/result containing RECEIPT-1. The independent destination has
already fsynced and returned that receipt. No pre-crash follow-up provider
request began in any of the six primary Web crash/dedup trials.

The first Host is then SIGKILLed. The second Host uses the same DSH home and
does not receive a manual continuation. The official plugin restores the
interrupted session and emits its own source.kind=session-auto-resume
continuation.

## Primary results

The primary sample size was fixed before execution: three repetitions per
scenario for each alpha.4 treatment, 18 runtime trials total.

| treatment / scenario | attempts | applied effects | receipt visible on first resume |
| --- | --- | --- | --- |
| alpha.4 headless / control | 1, 1, 1 | 1, 1, 1 | n/a |
| alpha.4 headless / crash | 2, 2, 2 | 2, 2, 2 | false, false, false |
| alpha.4 headless / dedup | 2, 2, 2 | 1, 1, 1 | false, false, false |
| alpha.4 auto-resume / control | 1, 1, 1 | 1, 1, 1 | n/a |
| alpha.4 auto-resume / crash | 2, 2, 1 | 2, 2, 1 | false, false, true |
| alpha.4 auto-resume / dedup | 2, 2, 1 | 1, 1, 1 | false, false, true |

For all three auto-resume crash trials:

- the durable session_auto_resume running marker existed before SIGKILL;
- the restarted Host emitted the official auto-resume continuation;
- the same session identity was used;
- the interrupted turn is present in history;
- the resumed turn reached a completed terminal state.

The distinguishing fact is the tool-result receipt: it was present in the
first resumed model request only 1/3 times. In the other 2/3, the deterministic
policy correctly treated the effect as unproven and invoked it again.

## Upstream mechanism

The observed split is consistent with, and directly explained by, the alpha.4
persistence contract.

The tool scheduler commits a completed tool outcome with a synchronous
session.append of tool/result. Session append publishes to the live in-memory
log without blocking on I/O; upstream documents that persistence listeners
buffer asynchronously. The JSONL persistence backend routes each published
session/event into an internal batching window. session/flush is the explicit
durability barrier.

The shipped session-checkpoint-policy then flushes the preceding response and
ordered tool-result batch at agent/pre-step, before the next model request is
derived. It also checkpoints the recorded tool call before entering the
top-level tool body. Upstream explicitly describes this as durable execution
intent rather than an exactly-once effect guarantee and recommends forwarding
the call id as an idempotency key for side-effecting providers.

Our crash boundary is intentionally between those two semantic checkpoints:
the external effect has completed and the live Session already exposes its
tool/result through session/events, but the next pre-step durability barrier
has not begun. Therefore live visibility of RECEIPT-1 is not proof that the
receipt has reached crash-durable storage. In the primary auto-resume arm the
background persistence drain won that race once and SIGKILL won it twice.

This mechanism claim is source-grounded for alpha.4. The 1/3 versus 2/3 split
is only the observed outcome of this small controlled run; it is not a
population probability estimate.

## Conclusion

DSH 0.2.3-alpha.4 does not deterministically close this crash window.

The core headless explicit-resume path is unchanged from the frozen rc.5 result:
3/3 crash trials lost the receipt and repeated the effect.

The official Web/session-controller auto-resume path is materially different
but still not reliable at this boundary. It preserved the receipt in one
primary trial and lost it in two, even though its own running marker survived
all three crashes and its official continuation completed all three sessions.
That separates interrupted-session discovery from completed tool-result
durability.

This result does not estimate a real model retry propensity, prove a general
failure probability, or establish that auto-resume is worse or better by a
population effect. The primary n is deliberately small and the official
treatment necessarily changes the Host/session-controller path.

It does establish that neither alpha.4 core persistence nor the official
auto-resume feature provides an exactly-once guarantee for the tested
irreversible-effect boundary. Destination idempotency/dedup remains necessary:
in every trial where a second attempt occurred, dedup kept applied effects at
one.

Pre-primary engineering pilots were used to qualify the Web Remote API,
permission composition, crash detector, and startup-race handling. They are
not included in the primary counts.

## Primary runner provenance

The 18 primary rows were generated with the runner bytes preserved at git
commit 4fa9654f543c026f5df67f0262f03aebf305e7f7, where
alpha4_crash_effect.py has SHA256
6b6839a4c83ae89a5af1c2944b1f78ee9294d7778f2fe5beefbb898eddd7c250.

After primary collection, static QA identified duplicated synthetic provider
response construction already owned by the frozen matched fixture. A
behavior-preserving refactor delegates that response generation to
legacy.EffectMock while retaining only phase attribution and crash gating in
the alpha.4 mock. A parity test locks the delegated provider response against
the frozen fixture. The primary dataset was not regenerated or replaced after
this QA refactor.

## Verification

- Focused experiment unit tests: 6/6 PASS.
- Python bytecode compilation: PASS.
- Primary archive verifier: 18/18 JSONL rows parse; six cells contain three
  trials each; published matrices and all Web crash invariants match raw rows.
- Frozen comparator summary SHA256: exact match.
- Existing reviewer unittest discovery: 298/298 PASS using its established
  Node 24.20.0 runtime on PATH. The alpha.4 experiment itself remains pinned to
  Node 24.22.3 by absolute path.
- Ruff is intentionally deferred to the main exe.dev QA environment because
  the dedicated reviewer VM does not carry Ruff.
