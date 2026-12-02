# Independent synthetic numerical reviewer calibration (#32)

2026-12-02. Frozen before any model calls, based on the verified OpenRCA archive 091df9bc4feebdfb4dc3919bf070996c841a9645. This is offline corpus preparation, not a measured model benchmark.

Three new synthetic numerical correctness families, unrelated to the receipt verifier and pooled-mean calibration: distinct closed-interval coverage, even-length median, and exact integer allocation. Each has one target-positive and one corrected target-negative variant. The five input witnesses per variant include ordinary matching controls and distinguishing boundary cases. Independent reference algorithms use bounded day enumeration, extremum removal with exact rational arithmetic, and round-robin unit allocation respectively. Fixed controls pass all tested inputs; this is target-specific verification, not general proof of absence of defects.

Model input contains the same explicit contract, existing review rubric, complete original numbered target and source metadata, rendered in literal text or JSON. No case label, opposite variant, gold, witnesses or answers are included. The two representations differ only in rendering, not source or generation controls. The manifest contains evaluator-only gold and 30 witnesses, plus 24 unique model/case/representation request identities. Never send the manifest or evaluator module to a model. Reuse existing Super and Lightning profiles, JSON output, no tools. No paid inference, production promotion or changes to the DeepSeek branch.

## Predeclared comparison

First qualify the frozen requests using the existing bounded no-tool transport. If a live experiment is separately undertaken, use two independent samples per model/case/representation (48 planned requests), alternate representation order across pairs and reverse it on the second repetition. Use each model's existing documented generation settings unchanged. Preserve all incomplete, invalid and unavailable outcomes, without retrying failed samples into the denominator. This is a small synthetic calibration of representation transfer, not a held-out real-PR parity result. A larger run is not authorized by the manifest alone.

Report transport completion, strict shape/anchor acceptance, independently confirmed known-target detection, unsupported and contradicted additional claims, negative-control abstention, input/output/reasoning tokens, and wall time separately. An UNKNOWN on a target-positive case is a miss; a BUG on a fixed control is adjudicated independently, not automatically a false positive. Compare paired outcomes and report each sample, not just averages; no statistical equivalence or causal generalization from this small corpus. Keep OpenRCA comprehension scores separate. No new infrastructure or mandatory provider dependency.

## Verification

Run the repository's existing unittest routes:
- PYTHONPATH=research/deepseek-harness:research/nemotron-reviewer python3 -B -m unittest discover -s research/nemotron-reviewer -p 'test_*.py'
- python3 -B -m unittest discover -s research/deepseek-harness -p 'test_*.py'
- PYTHONPATH=research/deepseek-harness:research/nemotron-reviewer python3 -B -m unittest discover -s research/nemotron-reviewer/openrca_fixture -p 'test_*.py'

Initial RED: missing corpus modules; GREEN: 5 new tests, 40 Nemotron + 154 shared + 1 upstream oracle tests PASS. Live calls: zero. No real repository or private data.
