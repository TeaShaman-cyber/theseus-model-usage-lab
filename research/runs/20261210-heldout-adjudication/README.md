# DeepSeek held-out cohort adjudication — 2026-12-10

Issue #39. Historical comparator bodies were opened only after all four frozen DeepSeek cases had immutable terminal dispositions. Comparator comments are treated as untrusted claims, not gold.

## Historical targets

All four frozen comparator targets were independently supported, but they are not one homogeneous defect class.

- Session Search PR530 / Codex: functional frozen-roster bug. A 108-roster plus one-extra corpus witness confirms the extra is silently excluded from load_roster, returned by the real lexical search, then causes top_metrics to access a SHA absent from roster sizes.
- Session Search PR504 / CodeRabbit: regression-test isolation gap. Removing the source-generation guard would not make the pre-existing mutation test fail because the outer-generation guard still rejects it. The isolated mutation later added in commit 460a4ca distinguishes the two checks.
- Dreaming Worker PR226 / CodeRabbit: functional error-classification bug. A rejecting response-body cancellation after HTTP 401 reaches the outer catch and returns DELIVERY_UNKNOWN, losing the known rejection.
- Dreaming Worker PR212 / CodeRabbit: existing-worktree CRLF hazard. The two pinned JSON blobs are unchanged across base and reviewed head; with core.autocrlf=true, updating an old checkout to the new -text attributes leaves stale CRLF bytes and wrong SHA-256 values until the files are explicitly restored from the current revision.

## DeepSeek result

Only two of four cases produced strict structured reviews.

PR530 produced four accepted findings. All four have independent support:
1. the same extra-roster functional bug as the historical Codex target;
2. missing target-stratum/token-count binding;
3. missing enforcement of the documented panel composition;
4. short-write publication / immutable-rerun durability failure.

PR212 produced one accepted finding. It is partially supported: the local operator page says Node 22 plus pinned dependencies but omits Python/Linux, while repository-wide QA docs and the underlying packet README already document Linux /usr/bin/python3. This is a local documentation completeness gap, not a globally undocumented dependency. The historical .gitattributes target was never read by DeepSeek, so it is unscored rather than a miss.

PR504 ended with parseable final JSON but failed the strict finding-anchor contract. Its claims are retained only as diagnostics: the LAB_NOT_EMPTY mechanism is real but not established as a contract violation; the stale-source_commit claim is unsupported because the recorded commit is the actual run commit and the probe did not change before the reviewed SHA.

PR226 exhausted the bounded request budget with no final review. Its historical target is therefore unscored, not a miss.

## What this supports

The cohort does not establish Codex parity or replacement quality. Only one historical target was scoreable under the frozen rules, and DeepSeek found that target independently. Three targets are unscorable because of invalid output, no final output, or explicit unread target coverage.

Across the four frozen cases: 111 requests, 8,167,613 prompt/quota tokens, 146,255 completion tokens, 135,457 reasoning tokens, and 1,250.53 seconds of runner time. The route was subscription-only; cash cost was not independently reconciled.

The useful conclusion is narrower: when DeepSeek produced a strict review on PR530 it found the independently confirmed comparator defect plus additional supported issues, but completion and coverage reliability are still too weak for a parity claim.

The evidence-based disposition for the parent reviewer question is: advisory candidate, not a replacement or merge gate.

adjudication.json is the structured disposition. Witnesses are small local reproducers and contain no comparator body or raw model output.
