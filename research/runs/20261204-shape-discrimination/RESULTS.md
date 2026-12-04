# Observed results

Frozen corpus and schedule: 20fe1da. Six independently admitted no-tool
Nemotron Super High packets completed on the verified transient systemd
route; all six terminal records report process success. No retry or paid
fallback. No temporary units remain.

| Packet | Adjudication | Input | Reasoning | Total | Seconds |
|---|---|---:|---:|---:|---:|
| mean-5-J | DEFECT | 300 | 1395 | 1909 | 17.159 |
| mean-underdetermined-I | INSUFFICIENT | 249 | 2164 | 2512 | 31.799 |
| mean-4-J | CLEAN_TARGET | 300 | 1553 | 1933 | 24.370 |
| columns-3-J | CLEAN_TARGET | 276 | 1441 | 1830 | 17.065 |
| columns-underdetermined-I | INSUFFICIENT | 224 | 907 | 1204 | 15.885 |
| columns-4-J | DEFECT | 276 | 865 | 1329 | 12.483 |

All six strict schemas, frozen identities, terminal stream evidence and
final-content digests independently checked. Each finding cites consumer.py
line 2 and the relevant producer structure. Both I answers correctly
distinguish insufficient evidence from a clean result. Both matching J
controls abstain and explain the matching cardinality. No additional
confirmed or unsupported findings in the observed packets.

Total usage 10717 tokens, including 8325 reasoning tokens; summed request
time 118.761 seconds. Account billing unknown. I is one shared ambiguous
packet per family, whereas J is two distinct packets, so do not interpret
the unequal group totals as a cost comparison. The deterministic identity
of opposite I prompts establishes insufficiency on these counterfactuals;
the six observations demonstrate correct behavior for this sample only.
Two synthetic mechanisms share the cardinality dependency family.
No historical PR generalization, robust savings estimate, or production
reviewer qualification.

Report replay:
    python3 -B ../../nemotron-reviewer/report_summary.py verify inputs.json report.json
    sha256sum -c SHA256SUMS
    sha256sum -c RESULT-SHA256SUMS

Next candidate: source-pinned historical cross-file cases with necessary
rather than redundant structural evidence; preserve the distinction between
conditional concerns, clean target controls and confirmed findings.
