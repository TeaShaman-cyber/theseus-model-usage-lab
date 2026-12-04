"""Partial positive relevance labels, verified after frozen retrieval."""
import json
from pathlib import Path

LABELS = {
    "translation_metrics": ("tests/test_translation_benchmark_core.py", "87-98: direct call and recall/MRR assertions"),
    "session_order": ("tests/test_authority_retrieval_benchmark.py", "19-25,41-46: run_benchmark checks; benchmark.py 63-78,128-139 supplies session order and ranks indirectly"),
    "budget_prefix": ("research/openrca/test_budget.py", "4-14: direct whole-card boundary, empty and oversized-card assertions"),
}


def evaluate(data):
    rows = []
    for c in data["cases"]:
        key = c["case"]["id"]
        path, evidence = LABELS[key]
        candidate = next(r for r in c["rows"] if r["path"] == path)
        row = dict(id=key, relevant_test=path, evidence=evidence,
                   source_sha256=candidate["sha256"],
                   candidate_bytes=c["candidate_bytes"], candidate_count=c["candidate_count"],
                   native_bytes=c["native_bytes"], composite_bytes=c["selected_bytes"],
                   combined_bytes=c["combined_bytes"],
                   native_found=path in c["native"], composite_found=path in c["selected"],
                   combined_found=path in c["combined"])
        rows.append(row)
    keys = ("candidate_bytes", "native_bytes", "composite_bytes", "combined_bytes",
            "native_found", "composite_found", "combined_found")
    return {"rows": rows, "totals": {k: sum(r[k] for r in rows) for k in keys},
            "limitations": "One positive label per case, no exhaustive relevance annotations. Session-order label indirect and shares execution of the whole benchmark; not a direct unit test. Correlated cases. No model evaluation."}


if __name__ == "__main__":
    print(json.dumps(evaluate(json.loads((Path(__file__).parent / "result.json").read_text())),
                     indent=2, sort_keys=True))
