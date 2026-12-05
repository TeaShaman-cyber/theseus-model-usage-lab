# CodeQL network census pilot (Model Usage Lab #30)

Transfer the artifact-only workflow from Brain CLI #37 at
66d896d433cf76f9d5450c835b700f6a072dad42: pinned CodeQL 2.27.6 bundle
and independent coordinate checks. Brain CLI's Go queries cannot be
reused verbatim in Python. No Code Scanning alert upload or new QA gate.
The hosted runner avoids installing a large bundle on the nearly full VM.

Compare a static positive/negative fixture, the original handler from
913ae5c6d0c4cc15f069a4fcf89004c9750e55ab, and current native_comparison.py.
Query returns syntactic member-call / callback-registration coordinates;
verify.py independently computes expected line/operation sets using AST.
It is intentionally not typed target resolution, path-sensitive ownership
proof, or proof of network deadlines. Aliases, indirect calls and exceptions
require later dedicated analyses and runtime witnesses. Same-line duplicates
are collapsed. Bundle hash pins the included Python library; pack wildcard
selects only the bundled dependency (no pack download).
The fixture must never be executed.

The first integration changes only native ComparisonHandler ownership:
ExitStack registers connection immediately on acquisition, response
immediately after getresponse, unwinds independently from final telemetry.
No retry, timeout default, billing, credential or result policy changed.
Existing dated research runs remain immutable; replay original controls
and source hashes at their recorded source revision, not this new head.

Acceptance for this pilot: hosted fixture and both source arms agree with
AST, artifact hashes and exact candidate/base provenance verified. A green
census is not evidence that all cleanup paths are safe.
