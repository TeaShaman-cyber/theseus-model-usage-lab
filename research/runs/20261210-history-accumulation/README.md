# Retrospective history accumulation and cache accounting (#49)

Read-only audit of all 111 provider request and response captures in
the frozen four-case #39 cohort. Source commit a3499c3e2f3b195e68acc3438974225ce31c1218.
No new model inference or production changes. Only aggregate
measurements are exported; raw request messages and SSE remain local.

Method: match provider-request.json to each phase result.json turn
by SHA256 of the original file bytes, in recorded turn order.
For every tool-role message, count UTF-8 bytes of its content serialized
as compact JSON with sorted keys and ensure_ascii=False. Within each
case, accumulate first observation by tool_call_id, and separately by
SHA256 of the serialized content. Count additional equal-content
occurrences within each individual request. This is byte accounting,
not token attribution. Include both phases and keep case namespaces
separate. No same-ID content changes observed.

Compare each previous message vector to the following vector by exact
canonical JSON equality, counting complete prior prefixes. All 107
adjacent transitions (including all four phase boundaries) preserve
the complete previous message vector; tool schemas are unchanged.
This is a property of the local outgoing requests, not proof of any
upstream tokenizer or cache implementation.

For each matched request, verify provider-response.sse against the
receipt response_sha256 and read only the final reported usage object.
All 111 response hashes verified, all prompt token totals match the
compact turn receipts, and all 111 report prompt_tokens_details.cached_tokens.
The compact turn usage objects do not include this field; retain that
distinction rather than treating missing cache fields as zero.

## Result

19,440,676 serialized tool-content bytes cumulatively transmitted;
1,218,774 at first call-ID exposure; 18,221,902 subsequent history bytes
(93.7%). Exact same-content duplicates inside individual requests
account for only 3,584 bytes. Not a forecast of savings from removing
history. Some tool results may never reach a subsequent model request;
counts are of visible request history, not every execution event.

Provider reports 7,638,272 cached prompt tokens out of 8,167,613
(93.5%); 529,341 difference. Cohort subscription quota accounting
still counted all prompt tokens. No cash discount or latency effect
is inferred. Exact prefix preservation and cache reporting are
separate observations.

Keep full literal history as conservative baseline. The already
recorded Context Driver experiments in #23 found a coverage failure
under tested eviction and marginal repeated-line encoding savings.
Do not rerun or promote those policies from these measurements.
The next distinct question is whether a bounded benign incremental
evidence presentation can preserve correctness and reduce weighted
input quota without disproportionate additional interaction, while
recording cached input separately. This audit does not establish a
safe eviction policy, a causal cache effect, or provider equivalence.
