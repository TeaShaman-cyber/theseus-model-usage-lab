# Research roadmap — 2026-12-10

[Coordination #13](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/13) · [GitHub Project #20](https://github.com/users/TeaShaman-cyber/projects/20) · [Repository scope](README.md)

## Purpose and boundaries

This lab owns the research graph: question → protocol → evidence → controlled analysis → reproducible receipt → interpretation / stop rule.

Infrastructure can measure or execute a study without becoming authority for its scientific conclusion. Preserve these separations:

- HTTP/provider success != model-quality success.
- A completed model turn != complete review coverage.
- Historical Codex/CodeRabbit findings are comparators, not gold until independently adjudicated.
- Association != causal mechanism.
- Missing usage, telemetry or source coverage is UNKNOWN, not zero.
- Issue/Project state is coordination metadata, not scientific acceptance.
- A negative result is a result; do not tune it away.

## Current research graph

Every currently open repository issue is mapped below. OPEN means tracked work, not necessarily active execution.

| Track | Canonical issue(s) | Current role / next evidence |
| --- | --- | --- |
| Provider usage, quotas and observability | [#1](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/1), [#12](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/12), [#19](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/19), [#21](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/21), [#22](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/22) | Separate passive usage/economics, provider anomalies and observability readback. Do not transfer cache/billing behavior between providers without measurement. |
| Governance, identity and upstream contribution | [#2](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/2), [#3](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/3), [#4](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/4), [#6](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/6), [#8](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/8), [#9](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/9), [#11](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/11) | Keep model provenance, credential authority, runtime drift and upstream pilot evidence distinct. PR #10 was revalidated against current upstream Hermes and merged as design-only documentation; Pilot A execution remains #11. |
| Multi-model and epistemic evaluation | [#5](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/5), [#7](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/7), [#20](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/20), [#25](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/25) | Evaluate councils, small helpers, falsifiability, abstention and belief revision without treating valid JSON or model agreement as truth. |
| Context / representation | [#23](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/23) | Owns Context Driver, task-conditioned evidence projection, retention/rehydration and open-weight mechanistic calibration. Reviewer experiments no longer append this work to #30. |
| CPU / open-weight reviewers | [#28](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/28), [#32](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/32), [#35](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/35) | Preserve negative small-model results; compare evidence packets, model families and executable-feedback designs only with matched resource/accounting controls. |
| DeepSeek reviewer parent | [#30](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/30) | Parent decision only: can DeepSeek-V4.1-Flash-1017 + native DSH be a useful Codex-class PR-review alternative at acceptable cost? Active work is decomposed into #39/#40/#41. |
| DeepSeek reviewer quality | [#39](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/39) | Primary missing evidence: blind held-out PR-level cohort vs independently adjudicated historical Codex/CodeRabbit observations. |
| DSH persistence / crash consistency | [#40](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/40) | Re-run the frozen matched crash/effect fixture on dsh-v0.2.3-alpha.4, with and without official auto-resume, instead of generalizing the rc.5 result. |
| Reviewer runtime reliability | [#41](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/41) | Extract custody, terminal-state and recovery mechanics from the research lineage into small reviewable units; semantic reviewer quality stays in #39. |
| FreeHand comparator QA | [#38](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/38) | Owns upstream FreeHand behavioral QA and comparator evidence. DSH-version freshness moved to #40. |
| Prospective representation replication | [#34](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/34), [#42](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/42), [#43](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/43) | #34 is parent; #42 qualifies the common interface contract, then #43 owns the independent-source ReviewBench cohort. Calibration != replication. |
| Manuscript / synthesis | [#33](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/33) | Candid synthesis only after underlying evidence is frozen; publication remains explicit author action. |
| Cross-layer physical hypothesis | [#14](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/14) | Keep the preregistered space-weather discriminator and controls; motivating episodes are not independent validation. |
| Coordination / hygiene | [#13](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/13), [#44](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/44) | Keep Project/roadmap synchronized, retire stale merge units without deleting evidence, and require narrow current PRs for reusable extraction. |

## Immediate dependency-aware priorities

### P0 — answer the reviewer question instead of polishing the laboratory forever

1. **[#39 — DeepSeek held-out PR cohort](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/39).** This is the primary missing evidence for #30. Freeze exact revisions, hide prior bot comments/fixes, run the native reviewer, then independently adjudicate both historical and new findings. Report per-PR completion, support, misses, abstention, evidence coverage, wall time and usage/cost.
2. **[#40 — current DSH persistence regression](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/40).** The matched rc.5/FreeHand crash result is version-scoped. Test alpha.4 core persistence and official auto-resume with the existing harmless fsynced effect ledger before making any current-upstream reliability claim.
3. **[#41 — runtime extraction](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/41).** Do not resurrect PR #31. Extract only coherent custody/recovery helpers and focused tests into narrow PRs when they are needed by #39/#40.

### P1 — independent comparator and representation evidence

4. **[#38 — FreeHand QA](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/38).** Keep paper/harness sensitivity and upstream defects separate from the DeepSeek quality score.
5. **[#42 → #43](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/42).** Qualify the common output contract first; only then run the independent-source ReviewBench representation study. #34 remains the parent, not the execution log.
6. **[#23 — Context Driver](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/23).** Resume only for a discriminating hypothesis. Do not run another short task merely to make a projection activate.

### P2 — retained research lines

[#28](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/28), [#32](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/32), [#35](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/35), [#25](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/25), [#20](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/20) remain valid research owners. They do not gate #39/#40 unless an explicit dependency is demonstrated.

## Reviewer-program facts that should not be rediscovered

- Native DSH on GitHub-hosted Actions has a verified keyless smoke and a bounded real BotHub synthetic tool-loop. That proves execution compatibility for the fixture, not Codex parity.
- DeepSeek 1017 found the historical PR259 empty-merge defect and correctly stopped alleging it on the corrected head; PR259 remains calibration, not a population benchmark.
- PR352 is a useful counterexample: long trajectories and growing dependency coverage did not automatically produce proportionate target coverage or a simple quality verdict.
- Context compression is not automatically beneficial. Age/lexical/static eviction retained calibration anchors but failed the held-out PR352 replay; do not promote it as a general policy.
- The repeated-line reference codec was reversible but saved only about 0.36% serialized history bytes on the observed corpus; park it until material repetition is measured.
- Missing usage is UNKNOWN, not zero. Incomplete review is not CLEAN. Transport success is not semantic acceptance.
- The matched synthetic crash/effect experiment showed FreeHand 0.1.5 and DSH 0.2.2-rc.5 both repeated the effect at the tested boundary under the same deterministic policy. That result is frozen evidence for those versions, not current alpha.4 behavior.

## PR hygiene checkpoint — 2026-12-10

- **Merged:** PR #37 (advisory CodeRabbit configuration); issue #36 completed after green CodeRabbit + Sonar checks and main readback.
- **Closed as historical merge units; branches preserved:** PR #27 @ 75947f9ef08aa191e58f2986c7d799688e6ea11b, PR #29 @ 058330c19c5a4ae98a7eae791772c707c109c22d, PR #31 @ 868a504bddacd18a2d66bd6d3a0a64b610283543. See #44. Closing these PRs does not reject their experiments.
- **Merged:** PR #10 was revalidated against open upstream Hermes #100973 and current upstream main, then merged as the canonical Pilot A design. #11 now points to the spec on main; implementation/evaluation remains separate.
- Do not reopen historical mega-PRs to land one helper. Start from the current authoritative source and extract a narrow change with current QA.

## Project V2 synchronization

[Project #20](https://github.com/users/TeaShaman-cyber/projects/20) is a private coordination projection. On 2026-12-10 all currently open repository issues were synchronized to the board. Active reviewer/context parents are marked In Progress; new child experiments start Todo until execution begins. Research Area and Evidence Stage are descriptive coordination fields, not authority or scientific acceptance.

The Project README carries the same reviewer decomposition as this file. If Project and Git disagree, Git/Issue evidence wins and the Project should be corrected.

## Infrastructure evidence registry

- Public observations: [theseus-public-observatory](https://github.com/TeaShaman-cyber/theseus-public-observatory); Observatory #11 stores the original OpenAI/Kp/G-R-S protocol.
- Hermes/provider operations: local-lab issues and observability documentation remain operational sources, not scientific conclusion authority.
- Reviewer execution: exe.dev Reviewer Lab is an interactive research harness; GitHub-hosted Actions is a separate execution surface. Runtime success on one does not prove the other.
- Grafana/Tempo/Langfuse are supporting observers. Local deterministic journals and exact Git/source identities remain independent evidence where available.

Do not mirror secrets, raw prompts/reasoning, private billing, account data or private trace identifiers into this public roadmap.

## Minimal research receipt

For each accepted result record:

issue; research question; hypothesis/null; exact source/revision; UTC coverage; protocol and frozen controls; aggregate measurements; independent witnesses/adjudication; falsifiers; limitations; disposition; reproducer/receipt SHA.

A negative result stays in the record. A missing measurement stays UNKNOWN.
