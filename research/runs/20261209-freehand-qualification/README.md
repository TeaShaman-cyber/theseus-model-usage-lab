# Freehand: independent comparator qualification (#30)

Owner approved Freehand as a distinct experimental arm, with observability and traceability required for research. Preserve the existing DSH baseline. Upstream microsoft/FreeHand pinned at 114545c3dfeaaa4c89a002c44178c88658ffd7d1 (2026-12-08, 0.1.4 preview, MIT). No upstream changes.

## Native runtime and independent witness

Freehand already implements content-addressed calltrace (blobs.jsonl and requests.jsonl), exact reconstruction of request bodies, context edit events, and session continuation. Its native trace is outside the editable transcript directory, but is not a separate OS authority: the Bash tool runs with the same permissions. Keep native trace for introspection and independently capture what crosses the provider boundary. Native calltrace records logical responses; raw HTTP/SSE evidence remains distinct. No external telemetry is enabled by upstream by default.

Ran the unmodified stdlib runtime's openai-chat provider in Bubblewrap on Reviewer Lab, with a scripted local HTTP/SSE provider. Agent has separate user/mount/PID/network namespaces, no network routes outside loopback, no provider credentials, only selected filesystem mounts, and a Unix socket to an external synthetic recorder (socat TCP-to-Unix transport). The recorder is outside the agent mount namespace; it stores raw bodies in its own directory, not in the agent's native trace. This is a bounded fixture, not a penetration test or production sandbox certification. The session/runtime copies and native trace were writable within this experimental sandbox; no real inference or secret-bearing access permitted. Commands were fixed by the synthetic provider, not a model. The real provider route needs independent admission, enforced resource bounds and isolation qualification before any dispatch.

The first run stops after two tool calls at max_turns; the first reads a synthetic value, the second edits transcript.json to keep the first item. The second process starts with the same session and ends after one final response. External witness records exactly three requests and SSE responses. Native Reader reconstructs 3/3 request bytes exactly, three successful response records, one edit with three removed items still present in trace blobs; synthetic evidence is in request two and absent from request three. Session ID equal across phases; fixture and upstream source unchanged. The mock usage counters are synthetic, not measured inference or monetary cost. No live requests, no automated retries, no new VM or image.

Reproduce: copy qualify.py to a new private directory on authorized lab, place exact upstream checkout at ./upstream, run the following command:

    env -i HOME="$PWD" PATH=/usr/bin:/bin LANG=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 python3 -B qualify.py

Requires Python stdlib, git, bwrap and socat; qualification/ must not exist. The run deliberately uses a fake provider. Archive preserves 31 selected files (43390 logical bytes), including both native and external logs, raw responses, original script, phase metadata and final transcript. Eleven copied upstream runtime files excluded only after verifying exact Git bytes; closed socket excluded. Independent Shell Probe verification checks all archive member hashes and lengths, pinned runtime files, raw request/response digests, SSE terminals, and exact native reconstruction of the three requests using pinned upstream Reader. No entire VM or native state backup asserted.

## Experimental protocol

- Compare existing DSH, stock Freehand, and Freehand with independent Theseus transport custody/metadata observability; keep observer behavior model-invisible and compare matched model/task/revision/resource conditions. Account for measurement overhead; do not treat different PRs as a controlled token-saving estimate.
- Use existing historical review corpus and independent behavioral or mutation witnesses. Preserve original answer, evidence validity, semantic adjudication, coverage, terminal reason, token/cost and timing separately. Preserve greetings/thanks, record any separate courtesy outside measured task.
- Keep immutable external evidence distinct from model-editable working context. No automatic context pruning, mandatory rereads, tool strategy or new prompt rules merely for the observer. Preserve all original journals, including failures.
- Existing Repository Relay enforces read/grep/glob only. Do not expand its allowlist to accommodate Freehand; qualify a distinct narrowly scoped model transport adapter with existing subscription admission, raw capture, lifecycle and trace metadata. Actual GLM compatibility and Grafana/Langfuse collector delivery not tested yet. No production replacement or universal model-quality claim.

report.json is the recorded synthetic result. No production changes.
