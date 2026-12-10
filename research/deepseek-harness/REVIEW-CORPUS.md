# Reviewer evaluation and training research (#30; related research #144)

Use the existing governed PostHog CLI as a discovery index, not as gold
or an additional authoritative datastore. No new service, Scout run,
dataset upload or training job is required.

## Discovery

Verified on 2026-11-30, after discovering the warehouse schema:

    posthog-cli api call execute-sql '{"query":"SELECT id, pull_request_url, original_commit_id, path, original_line, created_at FROM `dreamingworkergithub_teashaman-cyber_theseus-dreaming-worker__pull_request_comments` WHERE user.login = \u0027chatgpt-codex-connector[bot]\u0027 AND in_reply_to_id IS NULL ORDER BY created_at DESC LIMIT 50"}'

Aggregate of the same filter: 108 unique comment IDs, 32 PR URLs, 56
reviewed heads, zero missing original SHA. These are candidate comments,
not 108 verified independent bugs. Existing warehouse coverage may be
stale or incomplete; other repo sources expose review summaries, not
necessarily inline comments. Retrieve original comment, base/head and
repair from GitHub by exact identity.

## 2026-12-10 held-out intake route (#39)

The free-tier-safe v1 intake reuses the already-synced Dreaming Worker GitHub
warehouse source through the governed exe.dev posthog-cli wrapper. Do not use a
Signals Scout for this path: historical manual dispatches failed with an
internal PostHog HTTP 429 before a run was created, and current PostHog
Self-driving pricing has no recurring free tier after the initial trial.

The collector in cohort_intake.py requests metadata only and rejects any result
shape containing a body column. PRs 123 and 138 are excluded because they were
already used for historical calibration. A live read-only smoke on 2026-12-10
produced 166 comment metadata rows and 77 PR-revision candidates across 47
Dreaming Worker PRs. The archived candidate pool is under
research/runs/20261210-reviewer-cohort-intake/.

This pool is not the held-out cohort. GitHub exact source, review identity and
deterministic witness must still be qualified independently before selection.
No model inference occurs during intake.

## Evidence contract

- Candidate: repo, PR, original commit, comment ID, file, line.
- Accepted positive: exact original source, relevant requirement at
  review time, independently executable failing witness; repaired
  control must reject that same witness or satisfy intended behavior.
- Negative control is target-specific, not proof of bug-free PR.
- In blinded historical calibration, do not feed the later fix, evaluator's
  known answer or post-review witness as the answer. In actual repository
  review, existing tests, documentation and source at the reviewed revision
  are normal evidence and should be available. Do not confuse these modes.
- Split by whole PR and related defect family (including all its repair
  revisions), prefer time-forward held-out evaluation. Do not mix
  calibration examples with final test cases. Public code may already
  be in base-model pretraining; no contamination-free claim.
- Count completed/invalid/incomplete separately; adjudicate additional
  findings independently. Report precision/recall against verified
  targets plus actual usage, time, cache and provider billing.
- Before a new case: pin all source bytes and requirement; verify
  deterministic witness; distinguish exact source/guard replay from
  full workflow/receipt replay.

## Adaptation ladder

1. Baseline: same provider/model, plain API vs native harness. Record
   actual wire config and failures. Separate retrieval cost from model
   judgment. Existing two-case calibration is not whole-PR parity.
2. Prompt/playbook adaptation using training PRs only; compare unchanged
   held-out set. Include explicit intended base semantics for workflow
   review (PR base, push prior commit, manual/new-branch fallback), not
   ambiguous requirements introduced by the experimenter.
3. Investigate hosted tuning only if provider exposes supported API and
   data/license terms permit. Authenticated BotHub proxy GET
   /v1/fine_tuning/jobs returned 404 while /v1/models returned 200; no
   fine-tuning capability established on this route.
4. CPU runner candidate: Qwen2.5-Coder-0.5B(-Instruct), Apache-2.0.
   Inspect exact weight revision/license before use. Compare frozen model
   with LoRA adapter on same held-out split; start with tiny deterministic
   resource smoke, report wall time, peak RSS, disk, adapter size and
   accuracy. Prior Qwen2.5-0.5B-Instruct hosted pilot #28 had peak RSS
   3,387,504 KiB and all-BUG predictions; feasible inference, failed
   discrimination, not a fine-tuning result. No training on restricted
   MobileLLM derivatives or private histories by assumption.
   Standard public runner 4 CPU/16 GB documented at
   https://docs.github.com/en/actions/reference/runners/github-hosted-runners.
   PEFT reference https://huggingface.co/docs/transformers/peft.
   Candidate https://huggingface.co/Qwen/Qwen2.5-Coder-0.5B-Instruct.
   No training or data uploads performed. Review provider terms, model
   and code licenses, third-party comment provenance before training.
