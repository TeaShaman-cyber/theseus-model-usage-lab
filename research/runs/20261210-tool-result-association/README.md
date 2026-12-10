# Synthetic multi-document read-result association (#49)

Follow-up to 20261210-tool-result-format. Three paired fictional
catalogue and order tasks. Each contains 36 catalogue and 48 order
records. Five, six and seven positive order-line/catalogue-line
associations respectively, plus decoys and repeated-item orders.
The answer requires exact total cents and sorted source line pairs.
Ground truth is cross-checked by indexed and exhaustive joins.
The native and JSON renderings roundtrip all lines and metadata.
Within each pair only the two supplied tool-result texts differ.

Frozen prior to inference: six attempts, alternating native/JSON order,
DeepSeek 1017, automatic subscription-only NanoGPT route, requested
low effort, output cap 2048. Same synthetic read schema as prior pilot.
No actual tools, real files, private histories or retries.
Score strict response format, total correctness and evidence pairs
separately, retain incomplete outcomes, and record provider usage,
billing, quota and latency. Stop on failed admission, unexpected tool
execution request, ambiguous delivery or charge.
No global superiority claim from three pairs. This measures fixed
result presentation, not end-to-end harness performance.

## Observed results

| Arm | Exact tasks | Evidence pairs | Input tokens | Output tokens | Sum seconds |
| --- | ---: | ---: | ---: | ---: | ---: |
| Native | 3/3 | 18/18 | 8529 | 1095 | 10.830 |
| JSON | 3/3 | 18/18 | 8733 | 1305 | 11.814 |

No false/missing evidence pairs; all six strict answers, completed
streams and billing readbacks passed. JSON adds 68 input tokens in
each pair (2.39% aggregate). Subscription debit observed 17262;
recorded monetary cost zero. No actual tool execution or retry.
Unknown upstream identity; one realization per arm. Correctness is
at ceiling in both pilots. Timing/output counts are descriptive.
Neither global equivalence nor superiority is established. Keep
the native renderer as baseline. No production change.

Exact plan was regenerated on reviewer VM with the committed
generator and matching SHA256 before inference. Sanitized result
receipts were transferred to main VM and independently checked.
Raw SSE not retained; stream digests are observed, not replayable.
No account balances or request IDs committed.
