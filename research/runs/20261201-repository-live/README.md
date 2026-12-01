# Full repository review (#30)

Public 1f916-client snapshot 9886e90ca3eba7a59f9397273dbe57b44186384c.
Target http_transport.py; all tracked files at that revision readable,
no later fixes, no write/shell tools, no finding quota. Real repository
exploration, not a closed packet. Native DSH rc.5 and DeepInfra 1017.
Same proven per-response profile 65536/low and 120/600/610s clocks.
12 calls maximum as a paid session safeguard, not a target for tool count;
7500s service lifetime covers worst-case per-response envelopes.
These provisional bounds are chosen for the pilot, not model requirements.
No automatic retry, restart or second paid session. No publication.
Source snapshot obtained anonymously from Git, exact revision and file
hashes checked. Each turn retained privately, public aggregate only.
A scripted control on the full snapshot proves delivery, not model quality.
An incomplete result is never a clean review.

## Observed real run

Source ee3d37d, full snapshot 70/70 Git blob hashes checked. Native
agent ran 103.13 seconds, made 12 complete HTTP200/tool_calls exchanges,
29/29 tools correlated, 14 files read including 306/306 target lines.
Largest request 244279 bytes; 415679 response bytes. No network error
or incomplete SSE. Local request-count admission rejected the next
request, native exit1, no final review. Provider estimated cost
USD 0.00903015512; actual debit unknown. This was our pilot design
failure, not model failure. The runner removed the native home; raw
wire and event history survive but direct native resume of this run
is unavailable. See live-aggregate.json and the v2 follow-up.
