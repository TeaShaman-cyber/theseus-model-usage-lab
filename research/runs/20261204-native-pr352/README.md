# Native report-scope review: incomplete session (#30)

One further native DeepSeek-V4.1-Flash-1017 session on public Session Search
PR #352, original head e7331a2 and base 8418e9d. Same Harness 900b52a,
DeepInfra low/65536, native read-only tools, full Git diff and verified
snapshot of all 368 text blobs, all 16 changed files. Plan frozen in issue
#30 before dispatch. Historical fix and evaluator findings withheld.
Estimated admission threshold USD 0.42, remaining from previously agreed
USD 0.50 less the prior observed 8-cent aggregate billing group. This
threshold is not a hard billing cap. No automatic retry or fallback.

## Result and independent witness

INCOMPLETE: 16 HTTP200/DONE exchanges, 115.636 seconds, native exit 1.
Fifteen tool-call responses delivered, one rejected by repository path
policy. The last response proposed three glob operations outside the
authorized repository. Existing relay correctly rejected the proposals
(ToolPolicyError, downstream delivery FAILED); native process reported
stream ended without finish_reason. No final review was produced, and
the isolated source was unchanged. Do not score this session as a known
defect miss, a clean review, or evidence of provider outage. This is a
real end-to-end completion failure with a preserved permission boundary.
No policy relaxation or re-dispatch. Native-process receipt and all 16
wire/response digests checked; retained workspace private.

The historical target is a cross-file mismatch: qa/crap/run.sh collects
session_search and scripts, but qa/crap/report.py originally selects
only session_search for Python scoring. Historical Codex P2 on #352
discussion_r4728019135. Replayed later test_report.py from c00199a
against original and fixed report.py using existing isolated crapper
environment: Python 3.11.18, clean donor checkout
fdd0c01387e4211c74b23c2cdd11c06d90883838, crapper 0.1.0, coverage
7.13.5, tree-sitter 0.27.0, language-pack 1.28.0. Original: 2 pass,
1 fail (both tracked scripts absent); fixed: 3 pass. First candidate
venv lacked crapper; used the existing matching dependency environment
instead. Earlier archived Python 3.12.3 replay independently agrees.
No full target suite rerun or target repository mutation.

## Usage and account reconciliation

Input 839739 (cached 771328), output 14490 including 12194 reasoning.
Provider estimate USD 0.01323204232; 30 files observed. Target-line
coverage is not qualified because no final review exists. Across five
native sessions (four complete, one incomplete), estimated cost
USD 0.08801878232. Recomputed all five usage totals and matched one
DeepInfra December billing group exactly: 323923 uncached input,
4912128 cached, 142288 output tokens. GET /payment/usage?from=current
returned a group cost of 8 cents at readback. This is a cumulative
reported charge, not a separately established exact charge for PR352;
the value has not increased from the previous group snapshot even
though the units have. Do not infer the final debit or zero incremental
cost. Previous per-request ledger lookup returned HTTP404.

The failure is retained in the denominator of session completion
(4/5 selected sessions). The historical report-scope target remains
unscored for model detection. No general accuracy, cost, or reliability
rate claim from these selected observations.
