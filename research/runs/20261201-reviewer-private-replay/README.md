# Private DeepSeek stream replay (#30)

Source code head 70eaf9f9942ec300757bc0f47cc650249adfc788. Actual
recorded DeepSeek SSE on reviewer exe.dev VM, exact historical prompt,
runner and native DSH rc.5; provider connection overridden to a loopback
HTTP server, telemetry export disabled. No model invocation, no provider
network access. Original capture hashes and timing offsets verified.
Only aggregate outcomes and inert reproduction script archived here;
raw source recordings stay private on reviewer VM. Script is intended
for a private sibling replay directory beside original debug captures,
with cwd at repository root and pinned Node/DSH/PYTHONPATH. It must not
be run on public CI with private captures. No runtime code change.

Four independent cases, each one local replay request. Completed stream
2032951 bytes: normal native exit0; exact final and wire hashes; strict
review rejection remains anchor. Interrupted historical stream 2097366
bytes (>2MiB): whole captured prefix retained, no DONE/finish/final,
native exit1. Forced downstream socket shutdown: completed source bytes
and final preserved, native exit1. Timed replay of completed recording,
original relative arrival timestamps accelerated 20x, 17.419s received
span, native exit0, exact final, same anchor rejection. All four PASS.
Original capture sources unchanged, temporary duplicate replay directories
removed automatically. Private aggregate receipts retained for readback.
Scaled timing does not prove full-duration idle/headers boundaries or
external provider availability. No new finding or semantic model result.
