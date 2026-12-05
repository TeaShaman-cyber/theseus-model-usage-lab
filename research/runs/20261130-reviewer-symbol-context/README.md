# Symbol-level historical evidence calibration

Issue #30. Public Dreaming Worker PR138, head
0958a0429c54415173c59344ba7c8eb26d0eff52, base
e41b562a59bf7a38954a896315760a9f66bfb473. Target file was chosen after
historical finding was known: calibration, NOT held-out blind evaluation.
All functions in the newly added target file seed the graph, not the
review comment line. No Codex text, later fix, or witness in input.json.
Only original revision source, hashes, candidate relations, and explicit
unknowns. No model calls or production changes.

65 indexed functions/methods, 98 candidate edges, 575 unresolved call
sites. SQL recursive direct-call closure matches independent Python;
reverse test-call links added once, without recursively expanding the
other dependencies of those tests. Selected 11 symbols in 8 files,
including 6 test methods, 105 unresolved sites. Prior file-level closure
17 files / 37364 source bytes; new selection 10606 source bytes (3.52x
smaller). Serialized packet including metadata is 19950 bytes. These are
bytes, not tokens or model quality measurements. Full target retained.
Simple flat Python AST candidate analysis only: indirect calls, nested
scope, global rebindings and omitted module-level context are limitations.
Test links are not measured coverage. Semantic completeness UNKNOWN;
QA coverage for target UNKNOWN. No missing-evidence CLEAN conclusion.

Reproduce from this directory using trusted Dreaming Worker Git checkout:

```sh
export PYTHONPATH=$(realpath ../../deepseek-harness)
freeze=$(realpath freeze.py)
out=$(mktemp -d)
(cd /path/to/theseus-dreaming-worker && python3 -B "$freeze") > "$out/input.json"
(cd /path/to/theseus-dreaming-worker && python3 -B "$freeze" --metrics) > "$out/metrics.json"
cmp input.json "$out/input.json"
cmp metrics.json "$out/metrics.json"
sha256sum -c SHA256SUMS
```

Exact source hashes independently matched the previous historical receipt;
byte-identical regeneration observed. Five new deterministic tests pass,
69 total reviewer tests. Packet is an offline input artifact, not yet
wired to the native MCP runtime. Next compare full-source and selected
context with independent witnesses, without exposing gold data.
