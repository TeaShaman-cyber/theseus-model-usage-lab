# MiMo 2.6 Pro in existing DSH (#30)

Same frozen PR259 original assignment and all 301 source blobs as Kimi
and DeepSeek. Same read-only tool boundary, native scope feedback,
bounded transport retry, evidence and subscription admission.
Catalog profile: context 1048576, output cap 65536 (research cap),
reasoning_effort high, parallel_tool_calls false. The earlier source-only
MiMo probe used no explicit effort, so no claim of exact settings
equivalence. High follows catalog support, not equivalence to DeepSeek low.
No separate agent framework, no paid fallback. No retry of prior Kimi run.

Measure wall-clock availability at 180/900s, source coverage, useful
verified findings and false positives, logical/physical attempts and
quota. Keep strict formatting failures and normalized offline recovery
separate; prior Kimi reasoning-history mismatch remains an open issue.
Audit actual response aliases and cross-turn reasoning retention
independently; synthetic fixture alone does not establish live fidelity.
Sequential quota measurement; no new mandatory QA.
