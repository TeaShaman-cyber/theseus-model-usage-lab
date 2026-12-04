"""Post-hoc evaluation; do not modify the frozen selector."""
import argparse
import json
from pathlib import Path
import subprocess

LABELS = {
    "grouping": ("tests/test_real_corpus_exact_grouping.py",
                 [38, 39, 40, 41, 42, 43, 48],
                 "Direct qualified calls to compare_topk and assertions of target rank and distinct counts."),
    "compact": ("research/openrca/test_compact.py",
                [2, 6, 11, 12, 15, 17],
                "Direct pack/unpack roundtrip and ordinary data fidelity assertions."),
    "replay": ("research/model-pool/test_replay.py",
               [107, 109, 110, 111, 112, 113, 114, 115],
               "Indirect through simulate: class completion and min/mean/exact-quality output assertions."),
}


def native_grep(repo, case, paths):
    prefix = ["git", "-C", str(repo), "grep"]
    r = subprocess.run(prefix + ["-l", "-w", "-e", case["symbol"], case["revision"], "--", *sorted(paths)],
                       capture_output=True, text=True)
    if r.returncode not in (0, 1):
        raise RuntimeError(r.stderr)
    names = [line.split(":", 1)[1] for line in r.stdout.splitlines()]
    counts = {}
    for path in names:
        z = subprocess.run(prefix + ["-n", "-w", "-e", case["symbol"], case["revision"], "--", path],
                           capture_output=True, text=True, check=True)
        counts[path] = len(z.stdout.splitlines())
    return sorted(names, key=lambda x: (-counts[x], x))[:2]


def evaluate(data, root):
    out = []
    for c in data["cases"]:
        case = c["case"]
        label, lines, note = LABELS[case["id"]]
        by = {r["path"]: r for r in c["rows"]}
        native = native_grep(root / case["repo"], case, by)
        selected = c["selected"]
        out.append(dict(id=case["id"], relevant_test=label, lines=lines,
                        evidence=note, source_sha256=by[label]["sha256"],
                        candidate_count=c["candidate_count"], candidate_bytes=c["candidate_bytes"],
                        composite_count=len(selected), composite_bytes=c["selected_bytes"],
                        frozen_symbol_found=label in c["channels"]["symbol"],
                        composite_found=label in selected, native_grep_top2=native,
                        native_grep_found=label in native,
                        native_grep_bytes=sum(by[x]["bytes"] for x in native),
                        label_scores={k:by[label][k] for k in ("symbol","filename","fields","imports")},
                        limitations="One positively verified relevant test per case, not exhaustive relevance labels; native grep added post hoc, frozen results unchanged."))
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout_root", type=Path)
    args = parser.parse_args()
    data = json.loads((Path(__file__).parent / "result.json").read_text())
    print(json.dumps(evaluate(data, args.checkout_root), indent=2, sort_keys=True))
