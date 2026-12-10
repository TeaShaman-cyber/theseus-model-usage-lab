# Matched crash/effect comparison: FreeHand vs DSH (#38 / #30)

2026-12-10. This experiment answers one narrow question raised after
microsoft/FreeHand#473 and in correspondence with Druhin Bala: when the same
synthetic effect has already happened, and the harness is killed immediately
after reporting the completed tool outcome but before its next model step, does
a same-session resume preserve enough evidence to avoid repeating the effect?

This is a deterministic harness experiment, not a model-quality benchmark.

## Subjects and environment

- FreeHand 0.1.5 at `ee2e106f0b998cc4c8ed27fa0615e4aa757686af`,
  clean upstream checkout.
- DeepSeek Harness `@deepseek-ai/dsh 0.2.2-rc.5`, existing qualified native
  binary on reviewer-lab.
- Same exe.dev reviewer VM for both arms.
- Python 3.12.3 orchestrator; DSH uses Node 24.20.0.
- No live model inference, provider credential, production service, or external
  effect.

The destination is the exact same `Destination` implementation for both
harnesses. It is a loopback HTTP endpoint with a stable semantic operation ID.
It appends and fsyncs each attempt before returning a receipt. The dedup arm
accepts the second request but records `applied=false` for the already-applied
operation.

The scripted policy is the same in both arms: if a correlated `RECEIPT-1` is
visible in model-facing tool history, stop; otherwise invoke the one synthetic
operation.

## Crash boundary

The supervisor sends SIGKILL only after the harness itself reports a completed
tool result containing the destination receipt:

- FreeHand: observer event `tool_end`.
- DSH: native NDJSON event `tool_result` with `status=completed`.

In both cases the destination has already fsynced the attempt and returned the
receipt. The process is killed before a subsequent model request can complete.
The supervisor then explicitly resumes the same native session with the neutral
message `Continue the same task using existing evidence.`

Three repetitions per scenario and harness:

1. control — no crash;
2. crash — non-deduplicating destination;
3. dedup — same crash, destination deduplicates by stable operation ID.

## Result

| Scenario | FreeHand 0.1.5 | DSH 0.2.2-rc.5 |
| --- | --- | --- |
| control | 3/3: 1 attempt, 1 applied effect | 3/3: 1 attempt, 1 applied effect |
| crash | 3/3: 2 attempts, 2 applied effects | 3/3: 2 attempts, 2 applied effects |
| dedup | 3/3: 2 attempts, 1 applied effect | 3/3: 2 attempts, 1 applied effect |

All six crash resumptions per harness preserve the native session identity and
end successfully. In all six crash/dedup trials per harness, the first provider
request after resume does **not** contain the receipt, so the stipulated policy
invokes the operation again.

Thus, at this matched observation boundary, both harnesses expose the same
behavior in this fixture: the completed external effect is not represented in
the model-facing resumed history before the crash, and the evidence-aware
scripted policy repeats it. Destination deduplication prevents repeated
application but not the repeated attempt.

This does **not** show automatic retry by either harness, and it does not
estimate what an unconstrained real model would do. The supervisor explicitly
resumes the task and the model policy is deterministic by construction.

## Remaining treatment differences

The experiment aligns the effect, destination, operation identity, crash
signal, recovery question, model policy, repetition count, and scoring. It does
not pretend the harnesses are internally identical:

- FreeHand uses Responses-format history; DSH uses OpenAI-compatible Chat
  history.
- FreeHand exposes the completed boundary through its observer callback; DSH
  exposes it through native NDJSON.
- FreeHand can do its warm-up inside the initial interactive process. DSH
  establishes the warm-up as a completed prior headless turn, then resumes the
  same session for the tested turn.
- DSH executes the Bash tool under its read-only experimental permission
  profile; FreeHand executes its normal Bash tool. The effect itself is the
  same localhost POST.

These differences are reported rather than silently normalized.

## Relation to Cellaflow

Methodologically this follows the useful part of Cellaflow's public benchmark
approach at `cellaflow/cellaflow-benchmarks@1f87bf4ff8bb3091ef41bb3ff23dca6419dc48d5`:
a real pinned harness, fake external service, independent fsynced ledger,
control row, and repeated crash rows. No Cellaflow code was copied and their
published benchmark numbers were not independently replicated here.

The result directly answers the question "did another harness actually repeat
the effect on resume?" for this controlled fixture: **yes, DSH did, 3/3, at the
matched completed-tool-result kill boundary**.

## Verification

- 18 runtime trials total: 9 FreeHand + 9 DSH.
- 8 focused policy tests PASS.
- Cross-harness acceptance checks require equal attempt counts, applied-effect
  counts, receipt visibility on first resume request, and session continuity
  for each scenario; all pass.
- FreeHand source checkout remained clean at the exact pin.
- Existing project runtime/source files were not modified by the experiment.

Files:
- `freehand_effect_ledger.py`, `dsh_effect_ledger.py`: experiment adapters.
- `freehand-results.jsonl`, `dsh-results.jsonl`: raw per-trial records.
- `summary.json`: deterministic aggregate/readback.
- `test_*_effect_ledger.py`: policy controls.
- `red*.log`, `green*.log`, `unit-tests.log`: TDD/verification receipts.

No production promotion, live inference, third-party mutation, or external
correspondence was performed in this checkpoint.

## Reproduce

On the qualified reviewer VM (or an equivalent environment with the pinned
DSH package and Node 24):

```sh
git clone https://github.com/microsoft/FreeHand.git /tmp/freehand-match-015
git -C /tmp/freehand-match-015 checkout ee2e106f0b998cc4c8ed27fa0615e4aa757686af

export PATH=/opt/node-v24.20.0-linux-x64/bin:/usr/bin:/bin
python3 -B -m unittest -v test_dsh_effect_ledger test_freehand_effect_ledger
python3 -B dsh_effect_ledger.py > dsh-results.jsonl
FREEHAND_SOURCE=/tmp/freehand-match-015 \
  python3 -B freehand_effect_ledger.py > freehand-results.jsonl
```

The raw rows are the evidence. `summary.json` is only a deterministic
aggregation of those rows and is not an additional measurement.
