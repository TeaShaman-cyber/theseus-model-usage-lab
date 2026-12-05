# Completed scope-preservation contrast (#34)

All 16 frozen requests completed on the two existing NIM Nemotron profiles.
All HTTP 200 / DONE / stop / strict JSON; zero retries, zero new paid fallback.
Independent replay verified plan and wire hashes, process terminal receipts,
raw gzip/decoded hashes and visible final answers, with a bounded credential
pattern check. NIM actual billing is unknown.

| Model | Target detections base / rule | Refuted base / rule | Unsupported base / rule | Usable base / rule | Total tokens base / rule |
|---|---:|---:|---:|---:|---:|
| Super | 1/2 / 1/2 | 1 / 0 | 0 / 0 | 2/4 / 3/4 | 54376 / 72847 |
| Lightning | 0/2 / 0/2 | 1 / 0 | 0 / 1 | 2/4 / 2/4 | 41188 / 62963 |

Super found pagination in both arms. Neither model found the map target in
either arm; Lightning also missed pagination in both arms. Both corrected
pagination packets yielded no findings for both models. All map controls
were clean except Super baseline, which assumed tools/dev/check could be a
directory (100755 blob on both pinned revisions). Lightning baseline map
misdiagnosed SOURCE_SHA fallback; the actual push workflow at the pinned
original successfully checked out and verified source identity. The
rule-arm Lightning pagination answer instead claimed an absent unresolved
findings field should be interpreted as CLEAN: unsupported because missing
evidence does not establish absence of unresolved findings. No incorrect QA
attribution. These are separate from missed targets.

No improvement in target detection (1/4 each arm). Refuted findings 2 -> 0;
unsupported findings 0 -> 1. Usable answers 4/8 -> 5/8. Total reported tokens
95564 -> 135810 (+42.1%); Super +34.0%, Lightning +52.9%. No conclusion that
the rule is generally superior or inferior. One sample per cell and two
selected historical families from the same repo.

The map packet lacked the generated artifact format/neutral producer roster;
it is plausible this limited recognition. Do not repair the frozen trial
retroactively. A future separate contrast may add deterministic artifact
layout/path-type evidence without giving the target label. Do not promote
this instruction into the production reviewer based on these results.

All 16 raw streams (18,507,050 bytes decoded, 561,325 bytes gzip), exact
requests, outcomes, terminal receipts, independent witness code and scores
are retained on the research branch. No new archive, Drive copy, DeepSeek
calls or reviewer production configuration change.
