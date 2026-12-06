# Full PR259 MiMo final-output recovery candidate (#30)

Fresh original-head review, byte-identical assignment and 301 source blobs
to the previous MiMo control. Same high reasoning effort, 65536 output
cap, serial provider tools, scope feedback, transport retries, subscription
admission and service deadline. One opt-in final-output correction under
the remaining original overall native deadline. No forced correction if
deterministic normalization suffices. No rerun of consumed historical
session. The initial answer and corrected answer remain separately in
private provider/native custody, with per-phase diagnostic, session ID,
request offset/count, final hashes and verified retained tool IDs. Strict
validation runs unchanged after normalization and correction.

The exact full-PR entrypoint is exercised against the established pinned
DSH loopback fixture for successful repair, repeated invalid output and
normalization without additional inference. This validates integration,
not spontaneous model behavior. Prior three-model controlled tests at
95faf8d are separate evidence. Measure full wall latency, verified findings,
scope and transport outcomes and total usage, including correction.
No production QA changes or paid fallback. Retain existing run evidence.
