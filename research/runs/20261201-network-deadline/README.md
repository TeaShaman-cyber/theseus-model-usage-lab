# Hard body deadline and partial-stream custody (#30)

Base: b934c260889f336c2833497e3bd189b3960e1aa3. Experimental candidate and
test source: a71e281c741bdf0c355a831cc426ed589c423c41. This directory is a
research prototype; the production relay, provider timeouts, permissions,
review acceptance, existing QA gates, and model routes are unchanged.

## Mechanism and invariants

A monotonic body deadline must bound blocking network reads, not merely
be checked on the next SSE line. A one-shot watchdog shuts down a duplicate
transport file descriptor, then joins before returning. The duplicate is
not used for data I/O, and works for TLS sockets (SSLSocket.dup does not).
The original SSE decoder still owns the terminal marker and policy.
The watchdog starts after response headers; connect/header/write deadlines,
downstream writes, filesystem stalls, scheduler bounds, connection reuse,
and end-to-end attempt budgets remain outside this proof.

HTTPResponse.readline on chunked HTTP can consume partial body bytes
without returning them if a chunk is interrupted. The candidate uses
bounded read1 calls and line assembly; on error, already-observed pending
bytes are captured without decoding a fabricated terminal line.
Custody is the decoded HTTP entity observed by the adapter, not a TCP
packet capture or a guarantee of all bytes sent by a peer. A normal stream
stops at the existing terminal-line boundary; raw capture remains bounded
by existing policy. A timeout is not a completed review.

## Observations

- RED: original deadline overshot or missed late EOF; four new timing/custody
  controls failed as intended. A separate initial normal-control expectation
  was corrected to the existing terminal-line boundary.
- RED: three chunked-custody controls failed (partial JSON, partial DONE,
  prematurely truncated chunk). Two HTTPS controls failed because SSL
  sockets do not implement dup.
- GREEN: 13 loopback HTTP/HTTPS tests on both VMs, including chunked
  partial data, missing/partial DONE, byte trickle, and idle timeout.
  HTTPS uses an ephemeral locally trusted certificate with IP SAN,
  not disabled certificate verification.
- Existing reviewer suite: 110/110 on both VMs; reviewer VM uses pinned
  Node 24.20.0. An initial run without Node in PATH was an environment error,
  then passed with the existing pinned runtime.
- Native DSH 0.2.2-rc.5 replay: 8/8 on reviewer VM, four scenarios paired
  original line-level deadline vs candidate. Public, already-recorded
  Phi-4-mini fixture only, no inference. Exact expected decoded prefixes
  and SHA-256 verified independently against the fixture on the main VM.
  With 150 ms body budget and 650 ms delayed upstream, late line/EOF
  terminate at about 150 ms instead of 649 ms. Early EOF remains a failure;
  normal replies retain identical payloads and successful native completion.
  Normal-case timing is not a performance benchmark.
- Both Sonar checks at candidate source head SUCCESS; no full CI acceptance
  or production promotion claimed for this research-only directory.

## Reproduction

From this directory, with Python 3.12 and openssl:

    python3 -B -m unittest -v test_deadline
    python3 -B verify_receipt.py
    sha256sum -c SHA256SUMS

On the isolated reviewer VM with the existing pinned DSH and Node in PATH:

    python3 -B native_replay.py /opt/theseus-reviewer-dsh-0.2.2-rc.5/node_modules/.bin/dsh

Native replay output is a fresh timing measurement; do not overwrite
native-replay.json unless intentionally creating a new evidence record.
No external provider requests, credentials, or real review data used.

Next: model header/idle/total clock precedence, hard header deadline and
full attempt lifecycle, including cancellation cleanup and retry admission.
Do not install longer timeout defaults merely from the previous model grid.

## Replay-tool maintenance

2026-12-01: simplified/hardened replay source (native_replay.py, verify_receipt.py) for
Sonar. Original scripts and manifest remain at 2dcfd0d6fe5190d85802012ed1c7dc5d7099f608;
recorded observations, source pins and receipt bytes are unchanged.
The current manifest identifies maintained replay scripts; source.sha256
(where present) describes the historical source, not a later working tree.
Do not rerun paid calibration from this maintenance revision.
