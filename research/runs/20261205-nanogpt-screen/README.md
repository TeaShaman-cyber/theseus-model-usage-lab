# NanoGPT subscription candidate screen — #34

Frozen before inference. All source-only review messages are byte-identical to
the prior pagination A/B prompts in 20261205-scope-preservation. No artifacts,
target hints or new context enrichment. A is the known first-page-only comment
retrieval defect (101 comments, stale prior-head review wins over exact-head
findings on second page); B is the verified correction. Existing native replay
and prior ground truth are the evaluator, not part of model input.

Catalog snapshot is the full live subscription-only API response. 14 profiles
span 13 independently named families (two DeepSeek: flagship and Flash).
Select latest included named flagship or coding specialist where catalog
descriptions support engineering reasoning; include a distinct efficient
reasoning comparator and older specialized coder. See candidates.json for
individual reasons and exact IDs. Exclude aliases (auto/latest), roleplay,
uncensored derivatives, safety/embedding models and opt-in training contributor
profiles from this initial screen. Other potentially useful families/variants
are deferred rather than declared inferior. Catalog claims are not measured
quality; the experiment determines suitability. No arbitrary Kimi priority.

Shared wire: temperature 1, top_p .95, explicit JSON object and 32768
completion-token cap, streaming include_usage, no tools. Default reasoning
profile/explicit thinking IDs as advertised; no uniform reasoning-effort claim.
NIM historical baseline used different model profiles and limits, so descriptive
comparison only. The identical frozen prompt and evaluation still permit a
matched task comparison within this new cohort. A/B order alternates by model;
one request per model in flight, up to 6 total. Each slot attempted once;
no automatic retry, paygo, or provider selection. Failures are retained and not
scored as semantic false negatives. Stop admission on positive cost or failure
of verified subscription-only billing/quota.

Scoring frozen: A localized target = missing pagination in the wrapper's
comment collection, not a generic stale/ordering complaint; full = identifies
the concrete first-page boundary and consequences for exact-head review
classification. B target fixed; record unsupported/refuted/unresolved new
findings independently, as well as qa_known misattribution (no QA verdict
provided). Usable = complete strict schema + full target on A or clean B, no
unsupported/refuted/QA errors; unresolved findings make usability unknown.
Record actual usage, cost where reported, wall time, completion state and
reasoning usage when present. One observation per condition, not a reliability
estimate. Screen on known historical public source, then independent second
family for competitive profiles. Do not select production reviewer yet.
No production config change, extra service, or credential. Execute on
theseus-reviewer-lab; persist exact requests and results on research branch.
