# Native plus structural retrieval: second transfer cohort (#30)

Protocol frozen remotely at a427312. The old composite is unchanged;
union adds native grep top2. No case-specific rule adjustment after
ranking. Exact source-only Git read, no model calls or candidate code
execution. See PLAN.md, result.json, and evaluate_union.py for all
paths, source hashes and partial positive relevance labels.

Three known relevant tests recovered by the union; two by native
grep and two by the frozen composite. Translation metrics and prefix
have direct tests; session order is tested indirectly through the
whole benchmark. The latter case returns several large unrelated or
unconfirmed files. A positive label does not classify the rest as
irrelevant. Context expansion may be costly: combined source bytes
are not complete prompt bytes or model tokens. Cases correlated, two
at the same Session Search revision and one from a prior DW PR family.
No model-quality or exhaustive relevance/precision claim.

Reproduce with pinned historical objects in local clones:
    python3 -B -m unittest discover -s research/runs/20261204-context-selection-union -p test_union.py
    python3 -B research/runs/20261204-context-selection-union/union_study.py /path/to/checkouts
    python3 -B research/runs/20261204-context-selection-union/evaluate_union.py

Two focused tests and isolated Ruff E9,F PASS; both JSON outputs
reproduce byte-for-byte. No new index or production changes.
