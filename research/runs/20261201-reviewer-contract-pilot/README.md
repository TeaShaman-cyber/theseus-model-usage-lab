# HTTP external-contract context calibration (#30)

The completed numbered review at 6593643 reported three independently
reproduced behaviors, exact anchors 3/3, and missed the known ETag targets.
Inspection of its retained private model trace (response hash verified)
shows it considered weak versus strong tag mismatch but judged exact
comparison correct. This is observed output, not proof of internal cause.
The local historical README describes exact matching. The packet did not
contain the relevant HTTP standards. Do not equate omission with lack of
reasoning, or a reproduced behavior with a production blocker.

This candidate appends sourced, authored summaries of RFC 9110 and 9111
to the exact numbered packet. Original source, rubric, three-finding
bound, model, effort, token cap, transport, strict acceptance and
execution settings stay unchanged. No later fix, known failing test,
expected finding, target line or gold answer is added. Distinguish
request-condition evaluation from updating stored response metadata;
strict client behavior might be a documented project choice rather
than an unconditional RFC violation. No blanket weak/strong equivalence
claim for every 304 processing path.

Post-hoc calibration, not held-out validation. Hypothesis: external
contract evidence can improve justified findings or justified abstention.
Assess confirmed findings, false positives, missed known targets and
anchors; keep known ETag regression tests as separate project evidence.
A later rubric experiment may separate severity and the output cap from
discovery. This candidate intentionally does not alter that variable.
High reasoning share is not a failure metric; see MODEL-SPEC.md.

Use prepare.py to reproduce inert run.py.txt and pins.json. The existing
independent launcher and lifecycle scripts remain unchanged; copy
standards.txt beside the generated runner. No paid launch authorized
by this archive. Mock success demonstrates delivery and custody only.
