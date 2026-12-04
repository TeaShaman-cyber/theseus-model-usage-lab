# Literal shape hint: live J calibration (#30)

One prospective no-tool streaming Nemotron Super High request, reserved and
frozen at 0077bc5. Same target, wire settings and transport as I; only the
261-byte AST-derived shape appendix differs. The NVIDIA catalog advertised
this endpoint as free for development at dispatch; actual account billing is
unknown. No fallback or automatic retries.

| Metric | H | I | J |
|---|---:|---:|---:|
| Input tokens | 4003 | 3057 | 3145 |
| Reasoning tokens | 10795 | 11926 | 6598 |
| Total tokens | 15231 | 15457 | 10158 |
| Seconds | 124.982 | 148.279 | 85.287 |
| Confirmed target finding | yes | yes | yes |

J completed HTTP 200, stop/DONE and strict schema. One supported population
finding, no additional findings. Exact pinned source anchors agree with prior
native replay (17 vs 16). No proof that all other arithmetic is correct.
Compared with I, input tokens increased 2.88%, total decreased 34.28%,
reasoning decreased 44.68%, and latency decreased 42.48%. These are descriptive
single observations, not causal estimates. No corrected J control or holdout.
Next: paired repeats and corrected control before generalizing the effect.

Source and receipt identities checked; report replay PASS. The prior archive
is unchanged. Reproduce summary using the existing report_summary.py verify
command with inputs.json and report.json. No production changes.
