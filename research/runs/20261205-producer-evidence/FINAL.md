# Completed deterministic producer evidence contrast (#34)

Eight fresh requests completed: HTTP 200 / DONE / stop / strict JSON, zero
retries. Same two revisions and NIM model profiles as the prior map study.
Controls repeat the preceding baseline wire exactly; treatment only appends
neutral path observations extracted from the actual pinned Dekko output.

| Model | Localized target base / evidence | Full target base / evidence | Strict usable base / evidence | Refuted / unsupported findings base -> evidence | Total tokens base / evidence |
|---|---:|---:|---:|---:|---:|
| Super | 0/1 / 1/1 | 0/1 / 1/1 | 0/2 / 2/2 | 0 / 1 -> 0 / 0 | 19493 / 23005 |
| Lightning | 0/1 / 1/1 | 0/1 / 0/1 | 1/2 / 1/2 | 1 / 0 -> 0 / 0 | 22361 / 30353 |

Both treatment responses localized the actual failed grep (line 78).
Super gave a concrete, correct cross-artifact explanation, naming four of
five root-absent but detail-present paths and correctly marking qa_known
false. Lightning named all five and explained the grep failure, but its
assessment conflated absent root entries with exclusion from the whole map,
and qa_known=true is not supported by the packet. Its localization is
partial under the frozen full-target definition. Both corrected versions
had empty findings under treatment. Super baseline B hypothesized a
trailing-slash issue without establishing a valid producer artifact that
exhibits it; actual B replay and both directory literals in the observed
navigation contradict an instance on this pinned tree, not every possible
hypothetical map. Lightning baseline A misdiagnosed SOURCE_SHA on push;
prior exact historical run 47419035311 independently refutes that instance.

Full target 0/2 -> 1/2, operational localization 0/2 -> 2/2, strict usable
1/4 -> 3/4. Total reported usage 41854 -> 53358 (+27.5%), Super +18.0%,
Lightning +35.7%. Super's defective-case request alone 9919 -> 9949
(+0.3%); Lightning 11781 -> 17340 (+47.2%). Both treatment inputs add
475 prompt tokens for A, 533 for B. These are descriptive single-sample
observations, not estimates of population effects or monetary cost.

Prior semantic-rule trial on the same map missed both targets in both
arms. The new contrast supports testing producer facts further, not
promoting a generic extractor yet. Source-conditioned facts are not a
hidden-label-free end-to-end search benchmark; evidence selection matters.
Next test should evaluate transfer to another family, ideally one where
relevant facts are less obvious and both sides of the boundary are
available deterministically.

Original/fixed full local workflow step replayed with pinned Dekko
1.9.0: 1 -> 0; projections reproduced. Dependencies freshly resolved
and recorded, not claimed identical to historical CI. JSON schema 11
distinguished from package 1.9.0. Preparation errors (version conflation
and a relative-path verifier reference) corrected before admission. Three
new extraction tests and 46 existing transport/lifecycle tests passed.
All eight exact raw streams (7861378 decoded, 224579 gzip bytes), source
and request identities, final response hashes and terminal receipts
retained. Generator artifacts are disposable; compact observed projection
and replay script retained. No paid fallback, no reviewer production change,
no new persistent storage. Actual NIM billing unknown.
