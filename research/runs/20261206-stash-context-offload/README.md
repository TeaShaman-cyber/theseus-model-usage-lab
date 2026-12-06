# Offline context offload comparison (#30)

2026-12-06. Baseline: completed original PR259 GLM 5.4 Thinking,
8 requests, 23 unique tool results, exact source manifest (301 files).
Source receipt SHA256 8d5812c003abf35d207ad66e8dd761aeb01c942d66e597af145d6102d179a3d2.

- A: unchanged captured provider message histories.
- B: actual installed DSH 0.2.2-rc.5 ToolResultPruner.pruneContent
  with default configuration (8192/4096/1024 Unicode code points),
  applied counterfactually to every eligible result, regardless of
  pressure. This is not a run of native session compaction.
- C: actual Strands Stash 0.1.0 CLI and local daemon, replaying the
  same eligible results through a fixed local read-only MCP fixture.
  No attached harness, external source, analytics, writeback or inference.
  Release tag 8c3235b004aad68ee4c87ca6d9209634f903f121.
  Linux x86_64 archive SHA256
  c418b36d23507ae7bf359564efb3b616bd093d6472ee1e92225e857a5848418e;
  executable SHA256 e1a0074129d63c6139418ec65dc77c98299aa9b49a4db5c31eca3fc45586e7b7.
  Node 24.20.0 binary SHA256
  89af8424dd53e560b1933f87ba650d8bf57c83ca5a04600eefb31f416aabbae7.
  Installed DSH pruner library SHA256
  e86442e9a2403c392482b9035916e5610c251d62f3581892866404d69c064254.

| Metric | A | B | C |
|---|---:|---:|---:|
| Sum of serialized message bytes | 953991 | 742541 | 858843 |
| Tool message bytes | 681518 | 470068 | 586370 |
| Final message bytes | 188232 | 154710 | 172385 |
| Strictly observable target lines (of 1356) | 1334 | 752 | 886 |
| Original finding anchors observable at final request | 5 | 4 | 5 |

One scope denial retained byte-for-byte. B changed 3 distinct results.
C saved all 22 permitted result bodies exactly, hash-verified; the
replay took 1.324s including local startup. Daemon stopped and temporary
replay state removed. No global installation or production mutation.
These are serialized-message byte counts, not billed tokens. Coverage
is the existing strict read-evidence parser's result, not a measurement
of comprehension or all characters visible. Neither B nor C was
delivered to a model. No extra rereads or live tool-schema overhead
are included; different default thresholds preclude a general ranking.

Reproduce compare.py with the completed evidence directory under
~/.local/share/theseus-reviewer-live, the exact plan under research/runs,
the retained private snapshot workspace, pinned Node binary, DSH pruner
library and verified Stash executable. Replay scratch state is created
under the private ~/.cache/theseus-stash-replay directory and removed
after the run. Exact invocation from the repository root:

~~~sh
python3 -B research/runs/20261206-stash-context-offload/compare.py \
  ~/.local/share/theseus-reviewer-live/nanogpt-dsh-glm-pr259-final-repair-20261206/live \
  research/runs/20261206-nanogpt-dsh-glm-pr259-final-repair/plan.json \
  /opt/node-v24.20.0-linux-x64/bin/node \
  /opt/theseus-reviewer-dsh-0.2.2-rc.5/node_modules/@deepseek-ai/dsh-compaction-tool-result-pruner/lib/index.js \
  ~/.local/share/theseus-stash-study-v010/stash
~~~
Private result SHA256 43de28f7dfed74f2f6cf701c4964893cd52ff9715243f1c1f1c635e9ec6f5471.
Runtime reviewer-lab, worktree mul-dsh-stash-study, binary and aggregate
receipt retained under ~/.local/share/theseus-stash-study-v010.
Public upstream source inspection at d2de98fba4345284281092560f797ddce5f58e86
(retained local clone); version-specific CLI exercised at release 0.1.0.

Decision: qualify explicit source-range rehydration and immutable
evidence references before live comparison. Stash's mount/cache is
not the evidence authority. DSH owns context and tool admission;
do not expose the full Stash data root or relax repository scope.
Use equalized preview budgets as an additional control, and count
all rereads, raw/weighted tokens, time, target coverage and findings.
Do not change production or start another agent framework.

Related repaired PR259 run: terminal service failed after native final.
Five untracked Python bytecode files appeared in the live source
snapshot during supervisor-side independent QA. Their owner is exedev,
not the model's nobody user; child Python invocations in the tests
do not inherit the parent's -B switch. All 301 planned source hashes
remain exact. Finalization's indiscriminate UTF-8 decoding crashed
before a receipt; keep run INCOMPLETE, preserve the original files.
Read-only offline validation of the retained native/provider final
accepted 2 candidates and 5 unresolved, no repetition of repaired
empty/null merge defect; 7 requests, 168679 reported input,
1270/1363 target lines. This is descriptive, not an accepted negative
control. Final hash dc81e05c21125d2141c97ad9451cc019b0c0e2ad2bee5eebce89a037c19129a7.
Future QA must run on a separate disposable exact-source copy, with
PYTHONDONTWRITEBYTECODE=1 inherited; finalization must fail closed with
a durable diagnostic for extra or undecodable files.
