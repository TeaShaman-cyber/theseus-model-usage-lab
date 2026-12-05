# Composed network clocks (#30)

Base archive: 2fb98e6bc05537f01b5699bc5818eac7c6076394.
Experimental source and first host receipt: fe4dad0e3c5cd642a79745095cc34ed695c7ca22.
No production relay, provider, credentials, retry rules or QA gate changed.

## Model

Discrete integer ticks, a fixed attempt budget of 12, absolute header budget
of 6 after setup, absolute body budget of 8 after headers, and idle budget
of 4 since the preceding progress event. Exact ties expire (total before
phase before idle). Completion requires an on-time terminal marker; EOF
is incomplete and reset is error. Setup is charged to the attempt budget.

Python advances event by event; DuckDB independently calculates candidate
cutoffs and selects the earliest. Both agree on all 2,304 constant-gap
schedules and the model digest. These are enumerated synthetic outcomes,
not probabilities, measured provider performance or full source refinement.
The setup clock is abstract; DNS, TCP connect, TLS handshake and request
write interruption have not been implemented by this prototype.

## Concrete evidence

The header watchdog interrupts blocking getresponse on the duplicate
transport descriptor and is cancelled/joined before the body begins.
The previous body cancellation/custody prototype is reused, with the
remaining total budget taking precedence where it expires sooner.
The certificate is locally trusted; TLS verification is not disabled.
The runtime distinguishes socket idle errors from absolute deadlines;
near-simultaneous expiry classification is based on observed monotonic
time, not a proof of scheduler-independent exact tie classification.

RED: the old header adapter and unclassified body timeout failed five
tests (drip, header idle, body idle, body timeout, shared total).
GREEN: 11 model tests and 13 attempt tests on each host, including
12 concrete socket witnesses and one exact-tie unit test. The complete
body retains identical 94 bytes; incomplete body retains 81 bytes,
headers-only failures capture zero body bytes. The independent receipt
checker verifies status, bounds, hashes and coverage from both hosts.

Reviewer VM: existing 110 reviewer tests and previous 13 body-deadline
tests pass; no GitHub authentication added. Anonymous fetch verified the
pinned source. No provider traffic or paid inference.

The prior draft PR's Sonar reliability gate failed at 2fb98e6 (including
complexity findings in historical research scripts and native relay).
It is not waived; this archive is research-only, not an accepted merge.
No existing historical archive was rewritten to silence its warnings.

## Reproduce

From this directory (Python 3.12, pinned DuckDB and openssl):
    python3 -B -m unittest test_clocks test_attempt
    python3 -B verify_receipts.py
    sha256sum -c source.sha256
    sha256sum -c SHA256SUMS

Fresh measurements: python3 -B receipt.py (do not overwrite stored receipts).
Next: source-pinned connection/attempt lifecycle, no reuse of poisoned
connections, bounded cleanup, and retry admission without paid retries.

## Replay-tool maintenance

2026-12-01: simplified/hardened replay source (clocks.py) for
Sonar. Original scripts and manifest remain at 2dcfd0d6fe5190d85802012ed1c7dc5d7099f608;
recorded observations, source pins and receipt bytes are unchanged.
The current manifest identifies maintained replay scripts; source.sha256
(where present) describes the historical source, not a later working tree.
Do not rerun paid calibration from this maintenance revision.
