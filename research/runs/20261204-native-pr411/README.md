# Native configuration review and evaluator correction (#30)

One further native DeepSeek-V4.1-Flash-1017 session on public Session Search
PR #411, original head f936e46 and base 6f22df9. Same Harness 900b52a,
DeepInfra low/65536, exact Git diff, read-only snapshot and native tools.
479 verified blobs, 464 text files materialized, 15 explicitly omitted.
All four changed files included. Plan frozen in issue #30 before dispatch.
No later repair, evaluator label or historical review supplied. No retry,
fallback, live Grafana query, deployment or target code change.

29 HTTP200/DONE exchanges, service success, 336.197 seconds. Provider
estimate USD 0.02845630312 under USD 0.50 estimated admission threshold;
actual debit unknown. Input 2146709, cached 2053248, completion 45104
including reasoning 39144. All 29 request/response digests, plan identity
and process terminal readback verified. 26 files observed. All 888 lines
in four changed files observed, including 803 added lines. PARTIAL due to
unresolved questions.

## Evaluator correction (independent of model output)

Historical panel-a/panel-b in 20261204-historical-functional-qa on the CPU
schema branch assumed that quantile_over_time accepts exactly one quantile.
Official Tempo 2.5 release announcement dated 2024-06-04 expressly allows
multiple quantiles, including duration with .99, .9, .5. Current docs agree:
- https://grafana.com/blog/grafana-tempo-2-5-release-vparquet4-streaming-endpoints-and-more-metrics/
- https://grafana.com/docs/tempo/latest/metrics-from-traces/metrics-queries/functions/#the-quantile_over_time-function

The original #411 dashboard blob is identical to the earlier calibration
revision c5f86ff. The later #413 test on exact #411 head fails on one target
versus two; on dad4c6a it passes. That proves a configuration policy, not
TraceQL grammar invalidity. Historical #386 comments 7346657759 and
7346962649 document success of separate queries but not an observed parser
rejection of the combined query. Specific historical backend behavior
remains UNKNOWN. Exclude both panel variants from definite syntax-defect
accuracy scoring until independently qualified. Preserve original archives;
this is an explicit erratum, not a rewrite. Issue #30 comment 7421201688.

## Native reviewer adjudication

No finding claiming combined quantiles invalid. This cannot be counted
as a miss, nor as proof of clean syntax on the historical live backend.

- Timestamp format: on local jq 1.7 both exact duration selectors return
  value 2 for synthetic UTC second-resolution timestamps and fail with
  exit 5 for fractional seconds or numeric offset. Historical README
  explicitly describes second-resolution data. Conditional robustness
  limitation established; actual API input or Infinity engine behavior
  not proven, so no confirmed production defect.
- Five isPaused=false values confirmed. README requires successful
  authenticated query and time-window check before enabling and placeholder
  replacement. Risk arises if operator skips documented prerequisites;
  proposed fail-closed deployment improvement, not demonstrated violation
  of the prescribed workflow.
- QA gap confirmed by independent temporary synthetic mutations. Existing
  two contract tests pass with each of: success URL filtered to failure,
  mean selector returning constant empty list, dashboard referencing a
  nonexistent prefixed metric. These are survived test perturbations,
  not defects present in the original configuration. Original filters and
  referenced metrics checked; no claim that original selectors are broken.

The five remaining questions are unverified external/runtime assumptions,
not confirmed findings. Raw custody private in reviewer-lab
pr411-native-review-20261204. Aggregate contains observed results, not raw
trace replay. Four selected sessions cost estimated USD 0.07478674 total.
No general reviewer parity claim; continue research using independently
qualified historical behavior, without integrating reviewer into QA.
