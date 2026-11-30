# Explicit review rubric — native live contrast

Issue #30. Execution head bbdf4b2101cfe6c81523c7ada47c819bb9c13df1.
Owner authorized one paid native session, same expanded original producer
packet e068b26d, same DSH rc.5, model, low reasoning, no explicit provider
max_tokens, local cap 65536, same transport limits, no tools or retries.
Only task wording changed: protocol.txt, SHA256 15db83ead60a05f72e7038ef6fadfd17eaded1f4f08ca9ea60d0196e9ac471a7.
Prompt SHA256 f6cea5c662fad21b24b698b78c2f6b10711a619ebc3c98e5830ce628546e6684.
Existing output schema retained; priority guidance only, no priority field
or gate change. Max three findings; completeness UNKNOWN.

HTTP200 complete stream, native completed, three structurally accepted
findings. 7560 input, 23995 output, 23535 reasoning, 460 other output,
cache 0, 173.117s, API estimate USD 0.00779541. Grafana both spans OK;
Langfuse exact usage and deterministic completion score independently
read back. Billing exact epoch window 1796081297–1796081471 matches
7560 input and 23995 output. Reconstructed USD 0.00779541, provider
integer cents total 1; no per-request ledger ID.

Compared to prior expanded-context arm: 7383 input, 17909 reasoning,
165 other output, 127.462s, USD 0.00603729, one confirmed finding.
New rubric: two original-code confirmed findings, one unresolved, zero
established false positives. One finding repeats the prior Boolean case
from the earlier reasoning-contrast archive; serialized-size consistency
is a distinct witness but related defect family. The original fractional
card target is still missed. First witness search produced two accepted
cases then stopped at a summary JSON without rows. A subsequent tool call
was blocked by platform filtering; do not infer completion of that check.
Fixed-revision replay for the new size-consistency case remains UNKNOWN.
See adjudication.json. No claim of exhaustive coverage, causal superiority,
or population-level quality from single stochastic runs.

Dreaming Worker #166 inspired this trial: its split classification did
not outperform unified classification; a separate prospective neutral-first
and eligibility comparison improved on its authored synthetic set. That
is not direct reviewer evidence. Session Search recent window outside
indexed bounds (request a165fd59edd34588b16b73eb6ef20917); exact GitHub
issue read instead. No extra agents or production policy changes.
run.py.txt is inert historical evidence; do not automatically execute.
