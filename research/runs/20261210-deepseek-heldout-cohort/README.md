# DeepSeek held-out PR cohort — frozen before inference

Issue: #39

This cohort is frozen before any DeepSeek review is dispatched. It is intentionally small: four exact historical PR snapshots across two project repositories and four implementation domains.

## Scientific boundary

The historical Codex/CodeRabbit inline comment bodies are sealed. Only metadata needed to prove that a comparator observation exists at a pinned revision was used for selection: bot identity, comment ID, original reviewed SHA, path and original anchor line.

Do not fetch/read those bodies until all four DeepSeek cases have either:
1. an immutable completed review, or
2. an immutable terminal non-completion classification.

This prevents adaptive case selection or stopping after seeing the comparator answer.

Historical bot findings are comparators, not gold. After unblinding, each historical and DeepSeek claim must be independently adjudicated against the exact reviewed revision and contemporaneous requirements. Code not covered by a historical review is not automatically a historical miss.

## Inclusion rule

- exact reviewed snapshot was not previously used for a live DeepSeek review;
- final selected base is exactly the Git merge-base of base and reviewed SHA;
- ordinary functional/research code, not a security-review task;
- at least two repositories / implementation domains;
- manageable exact source/diff packet under the existing native read-only reviewer protocol.

Candidates with drifting historical base geometry (Session Search PR506; earlier PR504 and Dreaming Worker PR212 revisions) remain outside this first cohort until separately reconstructed.

## Frozen cases

1. ss-pr530-f1d377b8 — Session Search PR530, Python research experiment, Codex comparator.
2. ss-pr504-3515f46f — Session Search PR504, Python CLI/manifest/operator, CodeRabbit comparator.
3. dw-pr226-3445113b — Dreaming Worker PR226, TypeScript observability runtime, CodeRabbit comparator.
4. dw-pr212-949425a7 — Dreaming Worker PR212, JS evidence/operator/archive-byte contract, CodeRabbit comparator.

Exact SHAs, diff hashes, changed-file rosters and sealed comparator metadata are in cohort.json.

## Model protocol

Use the existing native read-only DSH reviewer lifecycle and immutable journal:
- exact base/reviewed identity;
- full literal history by default;
- exact pinned unified diff is valid provenance evidence;
- ordinary read/grep/glob; no source mutation;
- no historical bot comments, later fixes or evaluator gold in the model packet;
- no automatic retry;
- if a local request cap is reached after complete prior streams, same-session continuation is allowed only after state/journal verification under the existing lifecycle contract;
- incomplete/timeout/invalid is not CLEAN;
- preserve request/tool counts, wall time, reported usage and route/quota evidence separately.

The cohort is for DeepSeek quality evidence, not for Context Driver tuning.
