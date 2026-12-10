# Offline recovery reconciliation classification (#38)

2026-12-10. Research-only evaluation of recorded evidence. No model, network
destination, agent execution, or runtime changes. Related analysis:
https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/38#issuecomment-7581410077

## Contract and scope

This is a candidate classification for a fixture whose intended postcondition
is exactly one applied effect. It separates destination evidence, receipt
binding and reported terminal state. An authoritative-complete observation is
an explicit caller assertion about authority, scope, identity, freshness and
coverage; the evaluator does not establish those properties by itself.
Receipt values: absent, visible but unbound, independently matched, mismatch.
Terminal is true, false or unknown. The output is a research label, not a
decision to execute or repeat any action.

- UNKNOWN: observation is not qualified (even if a count or receipt exists).
- DUPLICATE: qualified count exceeds one; takes precedence over receipt state.
- CONFLICT: mismatched receipt, or matched positive receipt and zero effects.
- NOT_APPLIED: qualified count zero, without the above contradiction.
- RECONCILED: qualified count one, matched receipt and terminal true.
- APPLIED_UNRECONCILED: count one, without all reconciliation evidence.

NOT_APPLIED does not grant authority to act. A terminal flag and a matched
receipt are inputs, not proof of arbitrary task semantics. Multi-effect tasks,
concurrent mutations and live reconciliation adapters are out of scope.
The claim is falsified for this fixture if incomplete evidence yields
RECONCILED, a duplicate becomes success, or the same pinned input yields a
different classification.

## Historical replay

Input is the prior archive at commit
5e8459d559f1ac054a8e4c3323c2fd63e4ec81d2, directory
research/runs/20261210-crash-effect-ledger. All five input checksums verified.
The per-trial ledger is the authoritative synthetic fixture record; replay
checks operation identity, ordered attempts and counts against recorded totals.
Final terminal status uses successful exit plus scripted stop, not model
judgment of external success. The archived receipt-visible flag does not
independently bind a specific destination record to a final receipt; therefore
visible receipts are unbound. APPLIED_UNRECONCILED here means insufficient
archived evidence for complete reconciliation, not proof that the original
task was actually unreconciled.

| Phase | Observations | APPLIED_UNRECONCILED | DUPLICATE | RECONCILED |
| --- | ---: | ---: | ---: | ---: |
| Historical final | 18 | 12 | 6 | 0 |
| Historical crash prefix (retrospective) | 12 | 12 | 0 | 0 |

Prefixes are projections of the first ledger entry with the recorded missing
pre-resume receipt. They are not new independent trials or live queries.
DSH read-only observations are excluded because they measure a different
postcondition. No estimate of real-model failure rates.

## Reproduce

From this directory with Python 3.12.3:
```sh
(cd ../20261210-crash-effect-ledger && sha256sum -c SHA256SUMS)
python3 -B -m unittest -v test_reconcile
python3 -B reconcile.py | cmp - results.json
sha256sum -c SHA256SUMS
```

RED: initial test import failed before implementation (red.log).
GREEN: eight focused unittest methods, including 72 finite combinations of
count, authority, receipt and terminal status; historical replay checks exact
cardinality and aggregate labels. Repeated generation was byte-identical.
No production module is changed; broader runtime tests, coverage, mutation
and live qualification not performed for this isolated research analysis.

Next research question: independent receipt-to-destination identity and
explicit unresolved task status in a project-owned synthetic dataset.
