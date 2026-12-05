# NanoGPT incomplete-slot recovery (#34)

Owner authorized one fresh attempt of each of the 14 incomplete slots in
20261205-nanogpt-screen and 20261205-nanogpt-crap; 26 completed original slots
are not reissued. Original plans/results remain immutable. Same exact model
IDs, source-only prompts, default reasoning and sampling settings. Prior SSE
captures show all nine HTTP200 body deadlines had nonempty streamed reasoning;
one MiMo output ended at 32768 tokens; four 503 responses lacked diagnostics.
Recover rather than rank models by artificially interrupted answers.

Deadline: headers 120s (all prior successful headers arrived within 6s),
body 1800s, total 1920s, socket 1920s, service 1950s. Completion cap up to
65536 within current catalog (HY4 64000; Nex unadvertised retains 32768).
These are experimental guardrails, not model capability claims. Both
limits changed, so no isolated causal estimate of their individual effects.
Reuse the existing transport; bounded HTTP error receipt retains byte count,
digest and safe identifier metadata, not arbitrary response text. Six
concurrent slots maximum, one per model; no automatic retry after this
recovery attempt. Only same authorized NanoGPT subscription-only route.
Check live billing/quota before every admission, no paid fallback.

Independent replay and exact plan identity checks before/after. Score using
the original frozen criteria, separate completed review, target localization,
full target, corrected control, additional findings, and transport failures.
Combine original and recovery results as best available per original slot,
not as independent samples or an equal-condition leaderboard. Keep failures
and costs in separate attempt counts. No production configuration changes.
