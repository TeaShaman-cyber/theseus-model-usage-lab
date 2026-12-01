# CPU transport pilot (#30)

Reuse Dreaming Worker public pinned llama.cpp b12849 and Phi-4-mini Q4_K_M,
CPU only, GitHub hosted Ubuntu runner. Actual native DSH rc.5 through the
same buffered relay with response custody, local HTTP server on loopback.
One bounded 64-token provider generation per attempt, no external inference
API or secrets, no private source or capture in runner artifacts.

First execution 30d2513427cde45b2b1f1a533ab7fdcf4e78cdf9, run 46573806187,
artifact 15452171060, archive SHA256
be30501d1ec7c2aed5089b91c2f1c77c0351a344a6895e264b82077cbdf25fca.
Installation verified; HTTP404: local provider inherited DeepInfra endpoint
/v1/openai/chat/completions. Added explicit provider_path hook (default
unchanged); CPU route uses /v1/chat/completions. No paid fallback.

Second execution c5725c9ed4f072c519e5caf73d9c9f63d0f12766, run 46573989359,
artifact 15452360859, archive SHA256
4fc6e2f84d69586895695003d9e82e3a61cf943f727bbbbee972a3c300cd39f0.
Both downloaded ZIP digests verified. SUCCESS, 5.473s native roundtrip,
HTTP200/stop/[DONE], one request, native exit0; 180 input/12 output tokens,
14 SSE events, 3798 captured bytes, 46 final characters. Exact provider
text == journal == native final, all four hash checks true. No semantics
or reviewer quality claims. No long-stream/timeout proof from this CPU
pilot. Existing deterministic fault tests remain the boundary oracle.

Numbered target display candidate and quote diagnostics added at c5725c9.
On prior private real review: claimed 271 -> [273,283] AMBIGUOUS;
257 -> [259] RELOCATABLE; 94 -> [94] EXACT. No silent repair or relaxation
of existing acceptance gate. Original input sha256
6ba07d421e3533599e112bf877ff09511776f77d84854a9b870c5eda3c51d878;
numbered prompt 27229 bytes, SHA256
440ff9ae1f285e7a017cdaa4341cf45b70fa96b355b446ee4b0e77d668972858.
No inference on that prompt. 98 unit tests pass on both VMs (reviewer
first invocation omitted pinned Node PATH, corrected environment then PASS).
Next use CPU transport for real-stream integration, mocks for exact fault
injection, and separate bounded inference for semantic reviewer changes.
