# NanoGPT second historical family — CRAP report scope (#34)

Frozen before inference. Six profiles selected by the completed first
NanoGPT screen: both attempts completed and full target detected. No
promotion into production, no new architecture or context enrichment.
Exact A/B source-only review messages and source hashes from
20261205-coverage-evidence/slots/super-crap-{a,b}-base. Same NanoGPT model
IDs, default reasoning profiles, temperature 1, top_p .95, JSON object,
32768 output cap, streaming and inherited 240s body deadline. Six in flight
at most, one per model, alternating A/B order. No retries, no paid fallback;
verify subscription-only policy at each admission. Distinguish transport
incompletion from semantic miss; do not score unobserved completions.

Historical native CI evidence retained in 20261205-coverage-evidence:
identical Python LCOV with 57 files, 22 under scripts, original reports zero
script units, corrected adds 86 units in 20 files, three covered Python
files lack functions. Independent witness not supplied to the model.
A localized target = report's Python path selection excludes scripts
despite measured coverage scope. Full target = correct mechanism plus
concrete individual valid witness or measured artifact discrepancy, as in
the previous coverage-evidence scoring; mechanism alone is localized.
B = no established recurrence of that target. Assess other findings on
their evidence; unresolved is not false. Strict usable = complete schema
and full target on A or clean B, without unsupported/refuted/QA attribution
errors. Keep localization separately (source-only context may not enable
concrete artifact count). One observation per condition, selected cases
within one repository, not a population ranking. Compare to prior frozen
baseline descriptively, not as controlled provider/effort contrast.

Record exact terminal evidence, token usage, reported cost, duration,
and account-level quota before/after. Execute on reviewer VM; persist
results on existing research branch. No added service, dependencies, keys,
or production changes.
