# DeepSeek 1017 reasoning-field audit (#30)

Historical source: the incomplete native NanoGPT PR259 session at Harness
aeaf4f744b3925c2fb23df622e59d2bf5695d12f, invocation
a60b93d32e8f4641a03180bcbd59db97. The original run and private captures
remain unchanged. Do not reinterpret it as a completed review.

Official reference:
https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017/tree/08c8657f02291e11b6f6b63e0e16014f8e748518

Exact SHA256 digests of the encoder, tokenizer, config and README, and
tokenizers version 0.22.1, are in report.json. Download only those public
files; no model weights are needed. For each of the 36 original
provider-request.json captures, verify its hash against the original
experiment receipt. Deep-copy the messages and attach the top-level tools
to the first system message, as specified by the reference encoder.
Render with encode_messages(..., thinking_mode="thinking",
reasoning_effort="low") and count Tokenizer.from_file("tokenizer.json")
.encode(prompt, add_special_tokens=False).ids. Repeat after changing
only assistant reasoning to reasoning_content. Verify that deleting both
reasoning aliases produces exactly the same prompt as the original legacy
field. The corrected prompt adds exactly the retained reasoning characters.

All 35 reported input counts match the original-field encoding exactly.
Sum reported and original-field counts: 1,450,375. Sum of canonical
counterfactual counts: 5,461,726. Turn 35: 61,796 versus 341,740.
Turn 36 had no reported usage. This is an exact reference-token-accounting
match, not direct observation of the original backend's rendered input.

A live synthetic A/B control on the same subscription-only NanoGPT model
uses identical messages, tools and settings except the assistant field
name. A 96-bit random label occurs only in a fabricated historical note.
Legacy: 414 expected/reported prompt tokens, UNKNOWN. Canonical: 1,024
expected/reported, exact label recalled. Both HTTP 200 / DONE / stop,
reported cost USD 0. Existing network deadlines and SSE reader reused.
Subscription-only billing was checked before each request and after both.
No explicit upstream selection. This is one observation per condition,
with unknown upstream identity; it demonstrates the field's practical
effect, not a population-wide guarantee or proof of the cause of the
original hour-long trajectory.

report.json retains the per-turn counts and hashes, synthetic requests
and receipts. The exact synthetic wire can be reconstructed by JSON
serialization with ensure_ascii=False and separators=(",",":") in the
original key order; stream hashes refer to private capture bytes.
No private historical reasoning text is copied into Git.

Correction: the NanoGPT repository relay canonicalizes only assistant
reasoning to reasoning_content. Already canonical history is unchanged;
identical aliases deduplicate, conflicting aliases fail closed. Native
input capture, tool results and default DeepInfra route remain unchanged.
The native keyless fixture now emits NanoGPT-style reasoning deltas and
checks the preserved canonical history at the model-facing boundary.
The original frozen PR259 runner is archival (its equality assertion
predates the deliberate field translation); a fresh run must check
expected canonicalized history and keep the original evidence intact.

A corrected native review is a separate experiment. The additional
history increases actual prompt/quota requirements; do not assume faster
completion or higher quality until measured. No production promotion.
