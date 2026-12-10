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
