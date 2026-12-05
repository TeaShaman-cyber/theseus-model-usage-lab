# Corrected native DeepSeek PR259 replication (#30)

One fresh native session on the same historical PR, same source roster and
assignment, model, tools, requested reasoning effort, output and network
limits as 20261205-nanogpt-native-pr259. The intended intervention is the
NanoGPT assistant reasoning field canonicalization proven by the
20261205-nanogpt-encoding-audit. Keep the prior incomplete run unchanged.
Fresh isolated session and immutable source snapshot; no forced synthesis,
step cap, automatic retry or paid provider selection. Actual upstream
identity remains unknown, and a single replication cannot establish causality.

Reuse the previous runner and lifecycle with only new run identity and
canonicalized history equality in custody validation. Compare final review
and independently established findings, completion, read coverage, wall
duration, prompt/reasoning tokens and quota, including failures.
Private raw evidence stays on reviewer VM until classified and safely
retired; record safe aggregate and exact identities in Git. No production
promotion.

## Observed result, 2026-12-05

COMPLETED. All 16 streams completed, native exit 0, 35 correlated
tool calls/results, 22 files and 3,174 verified source lines. Full
1,356-line changed-file read coverage at 154.454s versus 2,011.157s
in the incomplete original run. 435.600s runner duration versus
3,752.413s; 40,589 reported reasoning tokens versus 285,050.
Input 718,122, cached 667,648, output 43,390. Quota delta 718,122;
all 16 reported costs zero. Original last incomplete turn has unknown
cost and token usage. Both lifecycle and per-turn capture hashes
independently checked; all prior emitted reasoning strings matched
canonical provider-facing history exactly. No duplicate exact tool
argument signatures. Grafana and Langfuse export HTTP 200.

Observable exploration: initial implementation, tests and documented
contract; then cross-backend SQL and candidate contracts, independent
benchmark evidence and fixtures, followed by targeted call-site searches.
Final turn ended stop, reported 18,425 reasoning tokens. No raw private
reasoning is reproduced here. Tool sequence and timing alone do not prove
semantic productivity. Full changed-file reads are not complete review
coverage: native assessment PARTIAL with 3 unresolved questions.

### Independent adjudication

- Historical empty merge default bug at functions/grouping.mjs:67 found
  again. Node v24.20.0 direct replay reproduced default empty error and
  explicit limit=1 returning []; agrees with previous archived witness.
  Default null throws TypeError, explicit limit returns GROUPS_INVALID.
- session_search/search.py:173 candidate budget/per-session saturation:
  same behavior independently reproduced in prior DeepInfra witness.
  Contract/policy ambiguity remains; not an unqualified new defect.
- functions/grouping.mjs:61: independent Node replay confirms empty
  occurrence group accepted, null occurrence converted to empty object.
  Contract describes provenance-bearing candidate events, but validation
  obligation for malformed inputs remains to be adjudicated.
- experiments/011-local-candidate-policy/README.md:14: confirmed stale
  limit keyword against exact function AST signature result_limit.
  Actual benchmark uses positional argument; documentation-only finding.

No target source changes or new model calls during adjudication.
Aggregate.json records both native trajectories and provenance without
private reasoning text. One observation per condition, unknown backend
identity, and distinct execution trajectories prevent a causal or
model-wide ranking claim. This is strong intervention evidence, not proof
that provider variation or transport failures have been eliminated.
