# Independent QA — snapshot-isolated GLM PR259 rerun

Date: 2026-12-06
Run ID: nanogpt-dsh-glm-pr259-snapshot-isolation-20261206
Base assignment: 20261206-nanogpt-dsh-glm-pr259-repaired
Model route: NanoGPT subscription-only / z-ai/glm-5.4:thinking
Source repository: TeaShaman-cyber/theseus-session-search-lab, PR #259
Harness commit recorded by the run: 2080610f219946ce085efc6d575889ee1c78c270

## 1. Snapshot-isolation acceptance

PASS.

- Exact source manifest: 301 files.
- Model-visible source tree: files 0444, directories 0555.
- QA copy: separate writable tree, exactly 301 manifest files.
- The same session_search.search import succeeded against both trees.
- The model-view import ran with bytecode writing otherwise enabled; read-only permissions prevented .pyc creation.
- The QA-copy import ran with PYTHONDONTWRITEBYTECODE=1.
- Neither tree contained .pyc files after the import canaries or target tests.
- Final manifest verification: 301/301 files, zero missing, changed, extra or unsafe paths.
- The historical runner and receipts were not modified.

The final experiment receipt is COMPLETED, source_unchanged=true, and snapshot_integrity.verified=true. The systemd lifecycle exit recorded service_result=success; Grafana and Langfuse lifecycle exports both returned HTTP 200.

## 2. Agent run and trace

Grafana Tempo trace: 517e649c29352a3eafd4c0794f0d60cf
Lifecycle exit trace: 8c89a32cb804d324aee43a616fd7327c

| Measure | Result |
|---|---:|
| Root duration | 224.802 s |
| Model generations | 11 |
| Tool spans | 26 |
| Tool requested / observed / results | 26 / 26 / 26 |
| Transport retries | 0 |
| Timeouts / tool errors / incomplete streams | 0 / 0 / 0 |
| Context request-projection spans | 11 |
| Input tokens (including cached input) | 342,044 |
| Cache-read input tokens (subset of input) | 295,424 |
| Uncached input tokens | 46,620 |
| Output tokens | 9,162 |
| Reasoning tokens | 6,408 |
| Subscription-weighted input quota | 684,088 |

The trace identifies every generation as nanogpt / z-ai/glm-5.4:thinking. The model identity is no longer projected as unknown.

### Context projection observation

All 11 request projections were append_only:

- message count grew from 3 to 40;
- canonical message bytes grew from 22,149 to 186,559;
- wire request bytes grew from 24,413 to 189,708;
- common-prefix messages grew from 0 to 38;
- removed suffix messages remained zero.

This short PR-review session did not exercise compaction, pruning or rehydration. It establishes a useful baseline: the DSH request history remained append-only, and the provider reported 295,424 cache-read tokens out of 342,044 total input tokens (86.37%). This is evidence of prefix reuse, not evidence that context compression works.

The run used subscription-only billing. The current NanoGPT usage endpoint confirms paid balance use is disallowed and paid overage is disabled. No paid fallback was used. Post-run weekly input quota remaining: 42,715,001.

## 3. Independent target QA

The separate QA copy was used; the read-only model snapshot was not modified.

| Test | Result |
|---|---:|
| Python: tests.test_corpus_search + tests.test_exact_text_grouping_conformance | 18 PASS |
| Node: functions/tests/grouping.test.mjs | 9 PASS |
| .pyc files in QA copy after tests | 0 |
| .pyc files in model snapshot after tests | 0 |

Biome was not run: functions/node_modules/.bin/biome is absent on Reviewer Lab, and no package installation or network fetch was attempted.

## 4. Finding adjudication

All three model findings were independently reproduced.

1. functions/grouping.mjs:91 — malformed occurrence objects are silently accepted. Direct probes with null, 42 and "abc" produced {}, {} and {"0":"a","1":"b","2":"c"} rather than a validation error. The helper is currently unwired from the real router, so this is a latent helper-contract defect, not yet a demonstrated production-route failure.
2. session_search/search.py:173 — candidate_budget is ineffective for a session-filtered query. On a one-session fixture with eight identical candidate messages, limit=2 returned two occurrences for both candidate_budget=2 and candidate_budget=8.
3. session_search/search.py:167-171 — result-limit validation is missing and budget validation is ordered after FTS query construction. limit=-1, candidate_budget=8 was accepted and returned zero rows; limit=0, candidate_budget=0 was also accepted. An empty query combined with a non-integer budget raised query contains no searchable tokens before the budget validation error.

The existing 18 Python and 9 Node tests pass, but they do not cover these three cases. This independent QA resolves the model review's 'tests not executed' uncertainty; the original model receipt is preserved unchanged.

## 5. Remaining uncertainty

- The private 20-row gold set needed to independently verify the claimed 20/20 ranking result is not present in the repository.
- mergeExactTextGroups() remains unwired; real router RRF ordering and the SQL/Neon group shape have not been tested end-to-end.
- Deterministic tie behavior still has thin explicit test coverage.
- Biome lint remains unverified because its pinned binary is unavailable on this VM.

No target-repository code was changed by this review or by the independent QA. The findings are recorded for a separate implementation decision.
