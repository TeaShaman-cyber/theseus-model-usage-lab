# Paired HTTP reviewer transfer — provider-blocked

Issue #30. Inputs and prompt pins committed before inference at
56bfc4eaf23442955981457ea1a3c42178416c55. Two historical cases, each
original and fixed, four single-request native DSH rc.5 sessions.
Same rubric as the previous experiment, adapted from a newly added
verifier to an existing Python module. Original contract excerpts
unchanged within each pair. No later tests, fix labels or gold in prompts.
All four keyless preflight checks passed and all real requests admitted
exact mandatory context. Low reasoning, provider max_tokens omitted,
local cap 65536, finite runtime and stream bounds. No tools, NLI or retries.

All four real requests received HTTP 502 on the credential-injecting
DeepInfra proxy route. Native runtime exit 1, no output or usage receipt.
Elapsed 4.740–4.775s each, provider model span 0.223–0.368s.
Four calls attempted, zero completed reviews; no inference quality,
recall or false-positive estimates are valid from these attempts.
Catalog GET returned HTTP 200 after failure; cause of generation failure
unknown. Concurrent submission was an experiment choice, not proof
that concurrency caused the failure. No fallback or automatic retry.

Independent Langfuse readback found both observations for each trace,
empty usage details; Tempo found error root and transport_error model
span on all four. Billing GET exact enclosing UTC window
2026-12-01 02:52:24–02:52:31 returned HTTP200, no matching model items
at observation time. No recorded spend in that window yet; actual
final debit UNKNOWN, not a proven zero. Original provider error body
was not retained by the existing relay.

Inputs remain suitable for a later bounded sequential retry with a
fresh provider readiness check. PR51 later-policy caveat still applies;
fixed versions are target-family controls, not whole-file clean labels.
Archive scripts are inert evidence, not automatic paid entrypoints.
No production changes or quality-policy promotion.
