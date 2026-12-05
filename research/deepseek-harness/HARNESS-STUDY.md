# Harness architecture research (#30; corpus #144)

2026-11-30. Study before adaptation. No external repositories mutated,
no third-party plugin installed, no paid inference or training triggered
by this study. GitHub source snapshots below were read at exact commits;
reported benchmarks are author evidence, not our replications.

## Historical and directly relevant candidates

- ToFu, MIT, [paper v1, 2026-07-13](https://arxiv.org/abs/2607.11423),
  [repository](https://github.com/NiuTrans/ToFu/tree/9beb2923fb4433e720758a09d0062e44d34419fb).
  On full 500-case SWE-bench Verified, same DeepSeek V4 Pro: ToFu 401/500,
  Claude Code 376/500, OpenCode 359/500. Reported mean total tokens per case:
  1,110,192 / 1,401,574 / 831,294 respectively. ToFu does not win every cost
  metric. This is issue repair, not review, and not V4.1 Flash-1017.
  Paper section 2.2 and appendix D: batched file operations, recoverable
  tool output previews, deterministic cold-context compaction with
  preservation of recent evidence, semantic compaction near capacity,
  cache-aware layout, bounded error recovery. Current source
  [compaction policy](https://github.com/NiuTrans/ToFu/blob/9beb2923fb4433e720758a09d0062e44d34419fb/docs/CONTEXT_COMPACTION.md)
  also separates working request view from durable transcript.
- [thevibeworks/deepseek-code](https://github.com/thevibeworks/deepseek-code/tree/d1a75a0568013d7056e388309749cc3e21444f1a),
  MIT, repo created 2026-08-05 before official DSH release 2026-08-13.
  src/engine/loop.ts distinguishes completed, error, aborted and max_turns;
  guards truncated tool arguments, bounds retry and handles repeated calls.
  No benchmark parity claim established here.
- [HenryZ838978/deepseek-harness](https://github.com/HenryZ838978/deepseek-harness/tree/518b171663a7d51bacc2b5ef91e8f149beaeaab5),
  MIT, repo created 2026-05-09. Protocol adapter, not official DSH.
  packages/core/deepseek_harness/tool_calls.py recognizes tool calls leaked
  into content. Treat such output as malformed on our strict route, do
  not automatically execute recovered content. Useful as a source of
  protocol regression fixtures, not a reason to expand authority.

## Review-specific architecture

- [Mira](https://github.com/miracodeai/mira/tree/3070ce1809af1038aaa85e4d6dbdb79e4c543758),
  Apache-2.0. README/benchmark-results.json report 50 Martian offline PRs,
  DeepSeek V4.1 Flash, medium reasoning, 16k output cap: precision 75.0%,
  recall 55.1%, F1 63.5, 87 TP / 29 FP / 71 FN; all 50 completed. Claude
  Code comparison 38.7 F1 from published benchmark, not matched model.
  Reported median 106s. Judge Claude Sonnet 4.5; potential judge bias,
  unmatched findings may be genuine; no independent replication.
  Source src/mira/index/jit_context.py: fetch bounded related files using
  HEAD tree/imports, no mandatory index. src/mira/core/engine.py:
  dedup before critique, evidence-aware critic, explicit incomplete
  summary on chunk failure. Critic exception keeps original findings;
  our acceptance should instead retain them as unverified. Reuse
  existing Repo Search/SpecD when needed rather than adding Mira's DB.
- [dsh-review-kit](https://github.com/XWH-0v0/dsh-review-kit/tree/d65779b2f07e81787229f18749e6340abc15e011):
  third-party repository, license field null, no LICENSE in inspected
  tree, despite README attribution to DeepSeek. Do not copy or deploy
  code without license clarification. Ideas only: quote anchors resolved
  by code, separate refuter, introduced/preexisting/unknown,
  explicit coverage, budget before fan-out. lib/verify.js normalizes
  model-origin/confidence/reproduction claims, not independently
  executable proof; lib/budget.js estimates lens count + finding count *
  verifiers; lib/subagents.js uses caller delivery and timeouts.
- [MichengAI/dsh-code-review](https://github.com/MichengAI/dsh-code-review/tree/f3c5235903e2c2ac622b006ab2ddd46b03b4ce8f),
  Apache-2.0. src/index.ts demonstrates native commands, subagents service,
  per-agent active review state and journal, explicit interruption/failure
  report. Candidate for licensed integration study; headless compatibility
  with our pinned DSH not tested.
- [Beyond the Model](https://arxiv.org/abs/2609.32459), preprint 2026-09-26:
  component ablations with NanoHarness; structured tools and task-specific
  subagents more consistently useful than indiscriminate context compression
  and generic subagents; +6.21 percentage points DeepSeek V4 Pro over
  mini-SWE-agent on ProgramBench. Not direct evidence for our reviewer.

## Map to native DSH and first controlled change

Pinned published DSH 0.2.2-rc.5 release source reference
[9bf478e](https://github.com/deepseek-ai/deepseek-harness/tree/9bf478edde5b14e6a15d3802a8834bdca83f2d97).
Native Cordis apply(ctx) and dependency injection, tools.register/defineTool,
typed canonical output and projection, cancellable tools, subagents and
deployment overlays. See docs/cordis-tutorial/01-first-plugin.md,
docs/subsystems/tools.md and docs/subsystems/subagent.md. Source-to-binary
attestation remains unproven, as recorded in initial pilot.

Concrete mismatch in our prior calibration: native read schema in
packages/fs/tool-fs/src/read.ts permits offset and limit, but our relay
rejected all arguments except file_path. The profile advertised grep/glob
while historical relay policy rejected them. Prior run b exact rejection
reason was not retained: mismatch is verified, causality unproven.
Disable tool-fs-search, allow only read in the experiment; permit valid
explicit full-file windows (offset=1, limit >= fixture line count and <=2000)
within the same exact path allowlist; require both source reads before
crediting a historical harness verdict. Test native keyless agent with
offset/limit and exact read-only advertised catalog. No general sandbox
claim. Full-files only is intentional for this calibration.

## Prioritized ablation plan (proposals, not completed experiments)

A. Plain API (existing).
B. Native DSH with accurate tools and finish/rejection receipts.
C. Evidence-first native plugin: fixed packet of diff, requirement and
   related source/test snippets by exact SHA. Deterministic bounded
   retrieval, no arbitrary host path, no new index or DB. Compare to B
   with same task and model; parallel read already supported by DSH, so
   measure whether batching actually reduces total requests/tokens.
D. Finding validator: verify anchor/changed scope mechanically, reject
   malformed claims, keep unknown separate; use deterministic witnesses
   when feasible. Independent same-model countercheck only for surviving
   findings, bounded shared budget. Never treat agreement as proof.
E. Optional specialized second pass only for measured coverage gaps.
   Compare fixed budget and actual spend, not a larger swarm by default.

Use PostHog discovery with exact source/witness from GitHub, split by PR
and defect family, blind held-out evaluation. Include nondefective controls
and incomplete outcomes. Keep independent deterministic QA as authority.
No automatic review promotion. Do not mix changes in one causal claim.
