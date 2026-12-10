---
id: behavior-evidence
name: Changed behavior test evidence
mode: warning
report: coderabbit
paths:
  - "research/**"
  - "qa/**"
  - "tools/**"
  - "scripts/**"
  - ".github/workflows/**"
---
Using the diff and visible repository evidence, identify material changes to executable research contracts: receipt integrity, exact source/model identity, resource bounds, missing or partial observations, matched evaluation controls, and independent deterministic verification. Inspect relevant existing or changed assertions. Existing tests may suffice. Keep non-executable scientific claims and experimental outcomes distinct from software behavior.

- Passed: no material executable contract change, or relevant assertions support each identified change. Cite paths.
- Failed (Warning): identify a concrete missing or contradictory assertion, citing the changed contract and tests.
- Inconclusive: necessary evidence or the contract cannot be established. Explain what is missing without inferring failure.

This is advisory review, not test execution, scientific acceptance, causal inference or a measured metric. Do not rely on private runtime evidence or PR comments. Preserve existing required QA and research acceptance boundaries.
