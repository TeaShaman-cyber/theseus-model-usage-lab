"""Frozen offline transfer of reporting-context feature selection."""
import argparse
import ast
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "20261204-context-selection-calibration"))
from study import fields, imports, references, git


CASES = (
    dict(id="grouping", repo="theseus-session-search-lab",
         revision="4209b8744f88a235c437bdbb853113098d7038db",
         target="experiments/008-real-corpus-exact-grouping/benchmark.py",
         symbol="compare_topk", test_root="tests"),
    dict(id="compact", repo="theseus-dreaming-worker",
         revision="47f13b44d6e50dddc81d092ad1802894b4ee3f08",
         target="research/openrca/compact.py", symbol="pack", test_root=None),
    dict(id="replay", repo="theseus-dreaming-worker",
         revision="d2125e2374776bc6085b788b46a075402342a7c3",
         target="research/model-pool/replay.py",
         symbol="record_task_outcome", test_root=None),
)
CHANNELS = ("symbol", "filename", "fields", "imports")


def nonstdlib(names):
    return {name for name in names if name.split(".")[0] not in sys.stdlib_module_names}


def select(rows):
    return {channel: [r["path"] for r in sorted(rows, key=lambda r: (-r[channel], r["path"]))
                      if r[channel] > 0][:2] for channel in CHANNELS}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def collect(root, case):
    repo = str(root / case["repo"])
    rev, target = case["revision"], case["target"]
    assert git(repo, "rev-parse", rev).decode().strip() == rev
    parent = str(PurePosixPath(target).parent)
    scopes = [parent] + ([case["test_root"]] if case["test_root"] else [])
    paths = sorted(set(git(repo, "ls-tree", "-r", "--name-only", rev, "--", *scopes).decode().splitlines()))
    source = git(repo, "show", rev + ":" + target)
    tree = ast.parse(source)
    seed = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == case["symbol"])
    keys, imported = fields(seed, constructors=False), nonstdlib(imports(tree))
    rows, omitted = [], []
    for path in paths:
        if path == target:
            continue
        rel = PurePosixPath(path)
        inside = str(rel.parent) == parent or bool(case["test_root"] and path.startswith(case["test_root"] + "/"))
        if not inside or rel.suffix not in (".py", ".sh", ".md"):
            omitted.append(path)
            continue
        raw = git(repo, "show", rev + ":" + path)
        text = raw.decode()
        key_overlap, import_overlap = [], []
        if rel.suffix == ".py":
            candidate = ast.parse(text)
            key_overlap = sorted(keys & fields(candidate, constructors=True))
            import_overlap = sorted(imported & nonstdlib(imports(candidate)))
        symbol_lines = references(text, case["symbol"])
        filename_lines = references(text, PurePosixPath(target).name)
        rows.append(dict(path=path, sha256=sha(raw), bytes=len(raw),
                         symbol=len(symbol_lines), filename=len(filename_lines),
                         fields=len(key_overlap), imports=len(import_overlap),
                         symbol_lines=symbol_lines, filename_lines=filename_lines,
                         shared_fields=key_overlap, shared_imports=import_overlap))
    channels = select(rows)
    selected = sorted(set().union(*channels.values()))
    by_path = {r["path"]: r for r in rows}
    return dict(case=case, target_sha256=sha(source), seed_fields=sorted(keys),
                seed_imports=sorted(imported), rows=rows, omitted=omitted,
                channels=channels, selected=selected, candidate_count=len(rows),
                candidate_bytes=sum(r["bytes"] for r in rows),
                selected_bytes=sum(by_path[p]["bytes"] for p in selected),
                symbol_bytes=sum(by_path[p]["bytes"] for p in channels["symbol"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout_root", type=Path)
    args = parser.parse_args()
    print(json.dumps({"cases": [collect(args.checkout_root, case) for case in CASES]},
                     ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
