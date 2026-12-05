# Kimi CLI native compatibility preflight (deferred)

Official MoonshotAI/kimi-cli 1.52.0, Linux x86_64 release SHA256
a676204f7804ed5dae87652a9d66f578e0718d5026c9cb1bfa32b9a5eace4208.
Keyless test passed: two requests, three native tools, synthetic
reasoning_content roundtrip, unchanged fixture. Initial attempts revealed
the writable working-directory requirement and absolute Glob directory.
Use separate writable work and read-only source. No external inference.

Owner subsequently requested reusing the qualified DeepSeek Harness
instead of developing a separate Kimi CLI integration. This preflight is
retained as protocol evidence, not a separate maintained execution route.
Official CLI emitted reasoning_effort=high without a DeepSeek thinking
object; no evidence this effort equals DeepSeek low. Kimi CLI live
qualification deferred. DSH explicit Kimi profile is the next experiment.
