# Private wire live attempt and buffered delivery repair (#30)

Execution head 646c3cf2bb4863d19de33cd75c9665755f687e4e, exact frozen
http-a-old packet. One authorized DeepInfra request, no retry. Raw bytes
are retained privately on the reviewer VM outside checkout. Provider HTTP200,
no finish, no [DONE], no final text, no per-response usage. 363.692s total.
Relay decoded 222625 reasoning characters; complete captured raw prefix also
contains the rejected last line. The native final event and stderr record
UND_ERR_HEADERS_TIMEOUT. Relay subsequently rejected the stream at 2097366
bytes, just beyond 2MiB. The runner temporarily patched a module-global limit
inside agent(), then restored it while the server was still receiving. This
is a supported causal diagnosis, reproduced independently at reduced scale.

Fix: bind each reader limit on entry, pass explicit 32MiB in prepared runner,
remove global limit and wire-transform patches from that runner. For private
buffered capture only, send SSE headers once upstream status/content type
passes and send periodic comment heartbeats on incoming lines. No model
content leaves the buffer until existing proposal policy and final journal
run. Downstream write failure does not interrupt upstream collection; no
second HTTP response after headers. Preserve 600s upstream deadline and
existing native/process bounds. No new paid call, no new service. Real long
run after repair still pending. Raw data never published or copied to CI.

Aggregate billing and raw-prefix hash are recorded separately. Billing counts
are account-window totals for this model; exact API response usage absent.
Private capture is not backup against VM loss; retain pending owner review.
