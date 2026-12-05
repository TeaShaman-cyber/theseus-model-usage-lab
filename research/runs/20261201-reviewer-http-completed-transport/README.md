# Completed transport, rejected review (#30)

Execution head a3b0962b585c784ec098e798b37fa1f53415bc21. One authorized
DeepInfra request on frozen http-a-old. Actual native DSH rc.5 exit 0,
terminal completed; upstream HTTP200/stop/[DONE]; full private wire and final
journal saved and hashes independently recomputed. Native review rejected by
unchanged mandatory-context anchor gate. No retry. Prior request is identical
after normalizing only generated working directory in native third message.
Raw content, reasoning and request/response bodies stay on reviewer VM.
352.479s total, 6902 input (6784 cached), 53705 output (53308 reasoning),
397 other output tokens, cost USD 0.01582077896, API and billing window counts
match (118 uncached + 6784 cached). Billing integer cents 2. Not a completed
accepted review. Previous timeout at 300s no longer occurs; this real run
ended before 360s and under 2MiB, so those two higher boundaries have not
been crossed in live inference, only keyless large-stream verification.

Three candidate claims reproduced independently by direct execution of the
original and fixed historical sources, network disabled. All three are still
present at the PR50 fixed revision. Candidate 1: a miss invalidation removes
unrelated cache entries (disposable cache; performance/behavior issue, not
established correctness blocker). Candidate 2: HTTP200 with string error and
no-store returns BLOCKED while retaining old cached body; subsequent 304
replays it, contrary to documented no-store invalidation policy. Candidate 3:
HTTPMessage with two Cache-Control fields public/no-store stores response,
contrary to documented no-store policy. Both latter behaviors independently
confirmed; no severity assignment or current-main defect claim. Original
proposals not automatically accepted: claimed line 271 has identical quote
at 273 and 283 (context points to 273); claimed 257 exact quote at 259;
94 exact. No quote escaping defect. Original known ETag weaknesses and
malformed validator policy missed. Historical tests replayed again: 4 old
FAIL, 4 fixed PASS. Fixed revision is not a globally clean control.

No raw model trace in repository. Aggregate repetition statistic: repeated
12-lexical-unit sequence fraction, not token repetition or semantic loop
proof. Full raw capture retained privately for owner inspection. This run
validates successful end-to-end transport on a >300s real response, not
reviewer quality acceptance. No policy change. Next experiment should use
stable source-line labels/independent candidate anchoring or narrower scope
before spending more on this same calibration. Other transfer arms remain
unexecuted after initial failed batch.
