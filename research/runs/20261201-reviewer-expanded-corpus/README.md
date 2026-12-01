# Additional historical review examples (#30)

Two public 1f916-client historical existing-file review inputs, original
source only, exact Git identities and segment hashes. Separate gold files
contain later test results and fix identities. Model input must contain only
the selected input, never this directory or gold. No new model run, no
holdout-generalization claim; investigators selected the cases with known
fixes. The native runtime is not yet wired to these input manifests.

PR50: 4 old failing assertions, 4 fixed passes (same later test file).
Weak/strong revalidation and malformed explicit validator policy are related
but distinct behaviors. PR51: 3 old failing assertions, 1 valid-input
control passing both, 4 fixed passes. Duplicate-key rejection is a later
explicit client policy; the original documents do not establish that all
JSON consumers must reject duplicates. Label it as later-policy behavior,
not unconditional original-spec violation. Use exact test file SHA and
names in gold to reproduce with Python unittest, no network. During initial
replay three PR50 tests had incorrect class names; corrected from the exact
AST and reran, final results are actual assertion outcomes, not loader errors.

Separate mutation QA candidates: original f335cdf and final d361aa6
Stryker artifacts 15273314013 and 15275544474, downloaded archive SHA256
verified, file source matches Git at both revisions. 393 mutants each:
298 killed/29 survived/66 compile errors -> 325 killed/2 survived/66
compile errors. Exact mutator/location/replacement match: 27/29 former
survivors now killed, two still survived. Artificial mutations are not
historical bugs, killed != independent defect proof. No replay or
model evaluation on these mutations in this step.

NLI transfer: Dreaming Worker #166 / PR169 independently human-labeled
SNLI sample, 10 each entailment/neutral/contradiction. Original 17/30
(7/0/10), insufficiency-first 15/30 (9/6/0); same Phi4 CPU, 60 calls.
Latest same-sample framing diagnostic (run 46539556806) full packet 18/30
(7/6/5), pair-only 15/30 (7/5/3). Full 3901 tokens, pair 3420;
not quality-equivalent. No production NLI gate or automatic context pruning.
Potential reviewer use: rank natural-language claims versus documented
contracts/counterevidence, preserve candidates and UNKNOWN; measure against
separate code witnesses. NLI cannot decide code behavior or authority.
First establish reviewer transfer on independent historical cases; only
then test whether optional NLI ranking adds value. No extra inference today.
