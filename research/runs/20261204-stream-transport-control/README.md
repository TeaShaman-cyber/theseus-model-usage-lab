# Fixed streaming transport control (#30)

One new streaming observation of the previously completed corrected-E
grouping case, not a retry of the two incomplete earlier requests.
Same prompt/source hashes and Super High model settings; stream=true
and include_usage added. Response limits: header 120 s, body 240 s,
total 300 s, socket idle 120 s. One observation per transport.
Existing network deadline tests 11/11 PASS, new projection tests
3/3 PASS, Nemotron suite 95/95 PASS; focused Ruff PASS.

| Metric | Archived nonstream | New stream |
|---|---:|---:|
| Prompt tokens | 1595 | 1595 |
| Reasoning tokens | 10800 | 10725 |
| Total tokens | 12489 | 12433 |
| Seconds | 96.064 | 97.222 |
| Findings | 0 | 0 |

Stream HTTP 200, headers 0.581 s, first SSE event 0.736 s,
terminal [DONE], finish stop, valid final JSON.
First event is not necessarily the first reasoning/content token.
Both outputs correctly abstain on the historical grouping control.
Reasoning text and raw SSE bodies not retained; final response and
aggregate usage only. Billing unknown. Offline report readback PASS.

Transport feasibility confirmed for this one sample. No evidence that
streaming lowers overall duration, fixes earlier 120 s timeouts, or
improves model quality. Those timeouts remain unresolved. No production
configuration changes, paid fallback, or further requests.

Preservation: plan and single-attempt reservation were committed and
remote-read back before dispatch; retain result and normalized report
in this same research branch before any new experiment.
