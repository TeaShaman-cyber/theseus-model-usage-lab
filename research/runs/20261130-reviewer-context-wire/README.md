# Context wire and reference encoding — 2026-11-30

Issue #30. No model calls, no external telemetry, no new agent capability.
The exact reviewer base is d30972fdf60e7d72ba78373159d7ac644812d9b2.
The probe wraps the existing loopback mock; it observes parsed outbound
OpenAI-compatible JSON and renders it using the public DeepSeek reference
encoder in chat mode. No provider rendering or model behavior is inferred.

## Evidence

- Eight native outbound requests: three historical read-loop requests and
  one packet request per published DSH version. The original smoke
  validation remains active.
- rc.5 user content is a string; alpha.3 uses text-block arrays. In both
  versions a mid-conversation system reminder is sent with user role and
  textual markup. Tool results remain tool-role messages on the wire and
  get distinct tool-result markers in the reference rendering.
- All eight reference token sequences are identical to the rendering
  with user text blocks joined by blank lines. Six controlled cases in
  wire.json distinguish equivalent textual packaging from changed
  separators and role boundaries. Two adjacent user messages also merge
  in this reference encoder. Token IDs, not just counts, were compared.
- Per historical run: 8940 total text characters across three requests,
  4010 unique role+text characters. This is repeated transmission, not a
  measure of cache hits or safely removable text.
- DuckDB independently reconstructs the proposal/result join: one result
  per replayed proposal in all six rows. It selects source lines 54–60
  of the public OpenRCA fixture with exact source and excerpt hashes
  matching provider_experiment.prepare(). Code-only reference input:
  1283 tokens for 79 lines, 119 for the seven selected lines. The range
  is preselected, not discovered by SQL; no whole-file coverage claim.

## Provenance and reproduction

Official sources:

- [DSH rc.5 context adapter](https://github.com/deepseek-ai/deepseek-harness/blob/9bf478edde5b14e6a15d3802a8834bdca83f2d97/packages/llm/llm-pi-ai/src/context.ts)
- [DSH alpha.3 context adapter](https://github.com/deepseek-ai/deepseek-harness/blob/841f76d3c51966375ebed9b25512ebce4ac02079/packages/llm/llm-pi-ai/src/context.ts)
- [DeepSeek reference encoder](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017/tree/08c8657f02291e11b6f6b63e0e16014f8e748518/encoding)
- [DeepSeek Recipe Chat Completions conversion](https://github.com/deepseek-ai/deepseek-recipe/blob/935817c66f5d6e64838f419692545f06787e485f/deepseek-recipe/src/protocol/openai/chat_completion/request/convert.rs)

See manifest.json for file hashes and exact runtime versions.
The downloaded encoder is not committed; verify its SHA256 and tokenizer
SHA256 against the manifest before importing. No model weights required.
Use the repo's pinned rc.5 installation, the independently installed alpha.3
candidate and existing native keyless fixture environment. The exact
candidate lock is retained in the reviewer VM (hash in manifest); it was
not transferred to Git. A regeneration attempt on the main VM used
Node 18/npm 9 instead of the measured Node 24/npm 11 and did not match
the lock hash; it is not an equivalent environment.

From this directory, the already-captured evidence can be analyzed
without Python dependencies or either Harness binary:

```sh
sha256sum -c SHA256SUMS
duckdb -batch -bail :memory: < analysis.sql
```

For a new controlled capture, use Python 3.12 with the recorded
tokenizer-requirements.txt environment, verified reference files and both
pinned DSH binaries, and run wire_probe.py with the existing
research/deepseek-harness on PYTHONPATH. The CLI requires
--encoder-dir, --rc and --alpha; it runs the existing public keyless
fixtures only. Do not use it as a production logger. Captured metadata
contains roles, shapes, hashes, counts and synthetic call IDs, not full
request bodies; fixture_lines are the existing public source. Repeated
runs need not have identical prompt hashes/token counts because
temporary paths are present in the Harness reminder.

## Decision

Use structured context internally for provenance and deterministic
retrieval; do not assume JSON block boundaries affect attention.
No DuckDB tool or runtime dependency added to the reviewer. The next
experiment should compare the same task and model with full vs selected
evidence, using independent witnesses and controls; keep scope, output
schema and model budget separate factors. Hosted provider tokenization,
model quality and cache behavior remain UNKNOWN.

## Replay-tool maintenance

2026-12-01: simplified/hardened replay source (wire_probe.py) for
Sonar. Original scripts and manifest remain at 2dcfd0d6fe5190d85802012ed1c7dc5d7099f608;
recorded observations, source pins and receipt bytes are unchanged.
The current manifest identifies maintained replay scripts; source.sha256
(where present) describes the historical source, not a later working tree.
Do not rerun paid calibration from this maintenance revision.

Follow-up simplification at source base 0dc71247fffa37679520356d1cf6b15b37ede56a;
original receipts are unchanged.
