# Document dependency expansion (#23)

Fresh authored exhibition records, three cases. Compare all available
bodies, static fee/usage selection, and deterministic expansion of
explicit "See document ID." references from those seed documents.
Same complete manifest and question within case. Expansion is not a
general natural-language dependency detector. Linked case requires a
two-hop chain through equipment and supplies; unlinked case contains a
binding adjustment with no reference from the seed documents; missing
case has an explicitly referenced unavailable record. Ground truth
authored separately. Eight focused RED/GREEN tests cover chain, cycle,
duplicate, absent/unknown source and the deliberate unlinked limitation.
Manifest role metadata does not identify every semantically relevant body.
Absence of a discovered reference cannot establish absence of dependencies.

Frozen before dispatch: nine independent fixed requests, alternating
three-arm order; DeepSeek 1017, automatic subscription-only NanoGPT,
requested low effort, output cap 1024. Same instructions within each
case; only bodies differ. Static and expanded requests are identical
in the unlinked and missing cases; do not treat as distinct evidence
selection policies there. Score exact responses and source identifiers,
including justified abstention. Preserve all negative outcomes.
Count bodies acquired and actual reported prompt usage, output, cache,
billing and time. No real data, actual model tools, retry, paid fallback
or production changes. Offline in-memory selection; no claim about
remote retrieval or real file I/O latency. One realization per arm,
three authored cases, not a population sample.

## Observed partial results

| Case | Arm | Bodies | Input | Output | Outcome |
| --- | --- | ---: | ---: | ---: | --- |
| linked | static | 2 | 337 | 141 | NEED_ARCHIVE;SOURCES=A-E |
| linked | expanded | 4 | 381 | 204 | exact total 300, all four sources |
| linked | full | 9 | 510 | 173 | exact total 300, all four sources |
| unlinked | expanded | 2 | 306 | 1024 | length, no final answer |

Stop rule triggered at fourth request, HTTP200/DONE but finish=length,
no visible final answer. Five remaining requests NOT_ATTEMPTED. Do not
retry the same experiment or impute unobserved answers. Four billing
readbacks agree exactly, recorded cost zero, combined observed quota
1534, output 1542, cached_tokens=0. Raw SSE not retained; stream hashes
record observations. Unknown effective upstream and effort.

Linked case: static response is a justified request for a missing
reference, not a false numeric claim, although it is not the final
task answer. Explicit expansion reaches the exact answer with 25.29%
fewer input tokens than full, or 44 more than the insufficient static
arm. If both static and expanded model calls were required in sequence,
their input would be 718, greater than the full arm's 510. This is
arithmetic on separate observations, not a measured live agent loop.
The deterministic expansion was done before model inference, not by
the model. Only one observation per arm.

Unlinked case: offline selection cannot reach the binding adjustment
W-S from the seeds using explicit references. The actual model run
was incomplete, not evidence of an incorrect numeric answer or of
why it exhausted its output allowance. Full and static responses in
this case, and all missing-source case responses, remain unobserved.
The eight offline tests still cover missing references and the
unlinked limitation, not model behavior. No general accuracy or
economic superiority claim.

Disposition PARTIAL / KEEP-AS-RESEARCH. An explicit reference is a
useful acquisition clue, not a completeness guarantee. Next question:
can an independent, broad relevance check find dependencies without
explicit links, with measured search and revalidation costs? Preserve
the full-source control and distinguish a candidate from proof of
sufficiency. No runtime change or production promotion.
