# Cross-file ranking review: streaming source-only baseline (#30)

Two previously unadmitted B cases from the stopped cross-file-ranking-review
plan, now a separately frozen streaming cohort. Both complete, valid final
JSON, HTTP200, stop and DONE. Previous G observations unchanged, including
the incomplete corrected G. No retry of uncertain prior requests.

| Case | Input | Reasoning | Total | Seconds |
|---|---:|---:|---:|---:|
| Original B | 1249 | 11013 | 12536 | 193.818 |
| Corrected B | 1404 | 20002 | 21569 | 172.226 |

Both exceed the previous 120-second nonstream socket timeout in total
duration. Streaming header seconds 0.590/0.509 and first SSE event
0.742/0.668. This establishes feasibility on these observations, not the
cause of previous timeouts or a guaranteed latency bound.

Original B misses the historical population mismatch and explicitly
identifies missing audit context. Its one empty-bucket division finding
is conditional, not a confirmed defect on the pinned valid roster (8 en,
8 ru gold queries, plus one gold control). Corrected B reports no findings
and also marks audit alignment unknown. No confirmed additional defects.

Prior original G with audit source and roster identified the actual
historical defect, input2159/reasoning8595/total11212/74.478s. Comparison
to original B suggests the utility of related-file evidence but is
confounded by transport, timing and stochastic sampling. Corrected G
remains incomplete. No matched causal B/G or general quality claim.
Original historical CI was not green; no marginal QA yield claim.
One selected historical pair, not held out. Actual charges unknown;
no paid fallback. No model reasoning text persisted.

Offline report replay PASS. Original B result was committed and remotely
read back before admitting corrected B. Both plans and reservations
persisted before their respective requests. No product changes.
