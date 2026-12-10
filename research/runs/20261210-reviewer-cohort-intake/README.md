# Reviewer cohort intake checkpoint — 2026-12-10

Scope: metadata-only candidate discovery for issue #39. This is a candidate pool, not the frozen held-out cohort and not a model-quality result.

## Route

Existing PostHog GitHub warehouse source -> governed exe.dev posthog-cli -> metadata-only pool -> later GitHub exact-identity/witness qualification.

No new PostHog source, SDK, event ingestion, Scout, workflow, model call, or paid action was used.

The governed launcher is posthog-cli 0.20.2 on theseus-exe-shell-probe, backed by the existing provider-held PostHog integration for project 649512. No PostHog secret is stored in this repository or receipt.

## Blindness boundary

The query deliberately excludes historical review body text. The persisted pool contains comment identity, PR identity, reviewed original commit, file/line metadata, reviewer identity, and timestamps only.

Dreaming Worker PRs 123 and 138 are excluded because they were already used in historical calibration. PostHog is a discovery index only. GitHub exact source and independently executable witness remain authoritative for qualification.

## Live result

- 166 top-level Codex/CodeRabbit inline review-comment metadata rows read.
- 77 distinct PR-revision candidates after excluding calibration PRs.
- 47 distinct Dreaming Worker PRs represented.
- Historical review bodies included: false.
- Candidate pool SHA256: 82b3c989a604852c002e51b9e2c0c65aaa90dc1e87449d38dadefc62d904cc59.
- Source repository family in this first pool: TeaShaman-cyber/theseus-dreaming-worker only.

This source still spans multiple implementation domains (for example TypeScript runtime/tooling and Python research tooling), but it is not an inter-repository cohort. Expanding warehouse sources would consume additional monthly synced-row allowance and is not authorized by this checkpoint.

## Free-tier boundary

A current PostHog billing readback for project 649512 over 2026-12-01..10 showed 586,016 ordinary synced rows through Dec 9 plus 270,583 free-historical synced rows; Self-driving/Signals credits were zero. Current PostHog docs state the warehouse free tier is 1M synced rows/month and Self-driving has no recurring free tier after the initial trial.

Therefore v1 reuses existing warehouse data and does not add a source or Scout.

## Next acceptance step

Select candidates only from this frozen pool, then independently verify exact GitHub revision, review identity, requirement, deterministic failing witness and repaired/negative control where applicable. Only after a held-out roster is frozen may DeepSeek see the model-visible review packet. Historical finding bodies stay hidden until adjudication.

## GitHub authority smoke

Four metadata-only candidates were independently read back through native GitHub after PostHog discovery: the first three candidates in the deterministic pool order plus the first candidate with a Python path. For each probe, comment ID, reviewer identity, PR URL, original commit SHA and path matched, and the source file existed at the exact historical commit.

The four probes cover JavaScript/TypeScript and Python paths. No review finding body was requested or persisted. This proves identity handoff for the sampled rows only; it does not qualify the historical finding as correct.
