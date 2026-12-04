# Practical native PR review (#30)

One user-authorized DeepInfra DeepSeek-V4.1-Flash-1017 session on public
Session Search PR #497. Native DSH 0.2.2-rc.5; pinned Harness 900b52a.
Native Git diff plus verified read-only text snapshot; no bespoke structural
projection, second model, automatic retry or fallback. Existing systemd
launch and custody reused. 565/580 files materialized; 15 nontext or
noncanonical text paths explicitly omitted from scope. Exact base/head and
prepared prompt recorded before dispatch in issue #30.

26 HTTP200/DONE exchanges, native exit 0, service success, 152.307 seconds.
Provider estimates total USD 0.01505382704, authorized admission threshold
USD 0.50 (not a hard billing cap). Actual account debit UNKNOWN.
1,118,967 cumulative input tokens, 1,049,216 cached (93.766%);
17,461 output including 14,000 reasoning. All 26 wire and response digests,
plan identity and process completion verified on reviewer VM.
11 files with verified read evidence. All 112 added/replaced head lines
delivered; 821 of 2,626 target-file lines not observed. Coverage PARTIAL;
not a certificate of correctness.

No findings. Model explicitly reports no test execution, uncertainty
about non-cooperating writers and external receipt schema expectations.
Independent source readback: original reconciled path called verification
with default include_corpus_counts=True and returned five count fields,
not a corpus_counts deferred marker. New path uses the same five fields
from the verified batch and removes the intermediate marker before receipt
write. Both execute within the existing mutation lock. Thus marker removal
does not establish an external schema change relative to original path.
No demonstrated new defect from the three caveats. External writers and
external consumers remain unverified. Historical PR head had 15 successful
checks including CodeRabbit, SonarCloud and review-gate; no new tests run
against target code in this session. No Codex-equivalence claim.

Raw private custody and native session retained in reviewer-lab under
pr497-native-review-20261204. Aggregate below is not a replay of raw traces.
No PR comment or production gate modification. One selected already-merged
case: useful evidence of practical feasibility, not general recall/precision
or future cost guarantee. Next: use a verified positive functional PR and
track changed-line delivery separately from whole-file coverage.
