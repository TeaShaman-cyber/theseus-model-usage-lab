# Constrained neuro-symbolic pilot: first CPU run

- Issue #25, PR #26.
- Executed source: f0d4ce382f9e2f0835aff8095dc173aa8df6e449.
- GitHub Actions run: https://github.com/TeaShaman-cyber/theseus-model-usage-lab/actions/runs/46272381769
- Artifact ID 15314885743; GitHub archive digest: sha256:2ed6d7da9b61cbdadca22dc54338c016f7cbd5cbcda9489e2e65f45b821f8314.
- Model Qwen/Qwen2.5-0.5B-Instruct, revision 7ae557604adf67be50417f59c2c2f167def9a775; exact downloaded file hashes and environment in receipt.json.
- CPU, float32, torch 2.8.0+cpu, transformers 5.9.0. 37.76 seconds measured process wall time, maximum RSS 3363224 KiB.
- All 27 model forward passes completed, no external model inference API; public model download only.
- Neural-only: 10/27; hybrid: 19/27; symbolic-only: 12/12 resolved, 15 unresolved. Of 9 paired improvements, all were in the 12 fully resolved cases. No improvement in the other 15. The model got 7/15 unresolved cases right, hybrid also 7/15.
- Gold labels equally represented (9 each), but their answer positions are not balanced (9/15/3). Synthetic fixture reuse across narratives and the pre-certified evidence make this a narrow mechanistic pilot, not independent evidence of general accuracy. Zero regressions are implied by correct masking in the fixture. No claim of synergy, semantic extraction reliability, or equivalence to larger models.
- Next experiment: counterbalanced answer positions, cases in which sound partial evidence leaves two admissible answers and changes a wrong neural choice to a correct one, and a separate test of evidence extraction errors. Compare rule-only with explicit abstention, rather than conflating unresolved with denied.
- Reproduction: from the executed source or unchanged pilot code, run `python3 -B research/neurosymbolic/verify.py research/runs/20261129-neurosymbolic-cpu/receipt.json`. All 27 rows rechecked after downloading the artifact.
