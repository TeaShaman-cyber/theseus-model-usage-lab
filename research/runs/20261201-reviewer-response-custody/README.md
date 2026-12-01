# Local response custody before Harness delivery (#30)

The preceding sequential attempt received a complete paid provider response,
then lost its final text on downstream BrokenPipeError. No new proxy or
provider integration is needed: the existing supervisor already buffers and
validates SSE. Explicitly attach ResponseJournal to a single public,
no-tool, pinned packet session. After HTTP200, [DONE], stop and no tool
proposals, save only the concatenated final content, SHA256 identities of
prompt/wire/final, and allowlisted usage metadata. Final content capped at
1 MiB; raw reasoning, request bodies and credentials are not retained.

Write and fsync a mode-0600 temporary file in an owned private directory,
then publish the fixed provider-final.json name exclusively and fsync the
directory before sending the first downstream byte. Existing receipts are
not overwritten. Journal error is separately recorded and delivery still
proceeds, so saving failure cannot silently masquerade as success. On
BrokenPipeError after delivery starts, do not attempt a second HTTP response.
Grafana/Langfuse export only allowlisted capture and delivery status, not
content or capture hash. WRITTEN means bytes written, not native acceptance.
Incomplete or length-limited streams and tool-bearing responses are not
saved as completed final receipts. This is local single-attempt custody,
not a guarantee against VM/disk loss before archival.

Prepared (not executed) run.py.txt is the previous exact http-a-old adapter
with only local custody wiring and a fixed sibling receipt path. For a new
explicitly authorized attempt, use a fresh mode-0700 directory on reviewer
VM, copy this template as run.py and the frozen http-a-old input.json and
protocol.txt from ../20261201-reviewer-http-transfer. Use the existing pinned
DSH runtime and PYTHONPATH. Invoke python3 -B run.py default once; no auto
retry. Check provider-final.json against capture_sha256, distinguish provider
completion from downstream/native acceptance, and independently adjudicate
findings even if native delivery fails. Do not execute provider output as
instructions. Preserve local artifacts until verified canonical research
archive; publish only inspected public-safe results, not raw telemetry.
No inference or persistent service was started by this change.
