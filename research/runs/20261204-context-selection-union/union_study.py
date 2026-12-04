"""Fixed second cohort for comparing native and complementary retrieval."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "20261204-context-selection-transfer"))
from transfer import collect
from evaluate import native_grep

CASES = (
    dict(id="translation_metrics", repo="theseus-session-search-lab",
         revision="67159ff4b9246e9009b12c33721d2620b9bec39e",
         target="experiments/005-translation-provider-selection/benchmark_core.py",
         symbol="retrieval_metrics", test_root="tests"),
    dict(id="session_order", repo="theseus-session-search-lab",
         revision="67159ff4b9246e9009b12c33721d2620b9bec39e",
         target="experiments/003-authority-retrieval-benchmark/benchmark.py",
         symbol="_session_order", test_root="tests"),
    dict(id="budget_prefix", repo="theseus-dreaming-worker",
         revision="47f13b44d6e50dddc81d092ad1802894b4ee3f08",
         target="research/openrca/budget.py", symbol="prefix", test_root=None),
)


def merge(composite, native):
    return sorted(set(composite) | set(native))


def run(root):
    results = []
    for case in CASES:
        c = collect(root, case)
        by = {r["path"]: r for r in c["rows"]}
        native = native_grep(root / case["repo"], case, by)
        combined = merge(c["selected"], native)
        c.update(native=native, combined=combined,
                 native_bytes=sum(by[x]["bytes"] for x in native),
                 combined_bytes=sum(by[x]["bytes"] for x in combined))
        results.append(c)
    return {"cases": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout_root", type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.checkout_root), ensure_ascii=False, indent=2, sort_keys=True))
