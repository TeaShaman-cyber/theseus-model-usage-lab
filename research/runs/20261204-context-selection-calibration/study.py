"""Offline context feature calibration on two fixed historical reporting cases."""
import argparse
import ast
import hashlib
import json
from pathlib import PurePosixPath
import re
import subprocess


CASES = (
    {
        "id": "ranking",
        "revision": "a8517c1b39e8ada7ed9d7d7ffeea7c19ad0bdf4d",
        "scope": "experiments/016-multilingual-ranking",
        "target": "ranking_probe.py",
        "symbol": "summarize",
        "expected": ["independent.py", "fixture.py"],
    },
    {
        "id": "crap",
        "revision": "e7331a26746322e8d6bd0ffec93921f8f7a2ec3a",
        "scope": "qa/crap",
        "target": "report.py",
        "symbol": "main",
        "expected": ["run.sh", "compare_js.py", "test_report.py"],
    },
)


def fields(tree, *, constructors):
    result = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Subscript):
            key = node.slice
            if isinstance(key, ast.Constant) and isinstance(key.value, str):
                result.add(key.value)
        if not constructors:
            continue
        if isinstance(node, ast.Dict):
            result.update(k.value for k in node.keys
                          if isinstance(k, ast.Constant) and isinstance(k.value, str))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "dict":
            result.update(k.arg for k in node.keywords if k.arg is not None)
    return result


def imports(tree):
    return {f"{'.' * node.level}{node.module or ''}.{alias.name}"
            for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)
            for alias in node.names if alias.name != "*"}


def references(source, name):
    return [i for i, line in enumerate(source.splitlines(), 1)
            if re.search(r"(?<![\w.])" + re.escape(name) + r"(?![\w.])", line)]


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args])


def collect(repo, case):
    rev, scope = case["revision"], case["scope"]
    paths = sorted(git(repo, "ls-tree", "-r", "--name-only", rev, "--", scope).decode().splitlines())
    sources = {}
    for path in paths:
        if PurePosixPath(path).suffix not in (".py", ".sh", ".md"):
            continue
        sources[path] = git(repo, "show", rev + ":" + path)
    target = scope + "/" + case["target"]
    target_tree = ast.parse(sources[target].decode())
    seed = next(n for n in target_tree.body if isinstance(n, ast.FunctionDef)
                and n.name == case["symbol"])
    seed_keys = fields(seed, constructors=False)
    seed_imports = imports(target_tree)
    rows = []
    for path, raw in sources.items():
        if path == target:
            continue
        source = raw.decode()
        row = dict(path=path, sha256=hashlib.sha256(raw).hexdigest(),
                   bytes=len(raw), symbol_lines=references(source, case["symbol"]),
                   filename_lines=references(source, case["target"]),
                   read_fields=[], all_fields=[], shared_imports=[])
        if path.endswith(".py"):
            tree = ast.parse(source)
            row.update(read_fields=sorted(seed_keys & fields(tree, constructors=False)),
                       all_fields=sorted(seed_keys & fields(tree, constructors=True)),
                       shared_imports=sorted(seed_imports & imports(tree)))
        rows.append(row)
    rankings = {}
    for channel in ("symbol_lines", "filename_lines", "read_fields", "all_fields", "shared_imports"):
        rankings[channel] = [r["path"] for r in sorted(rows, key=lambda r: (-len(r[channel]), r["path"]))
                             if r[channel]]
    return dict(case=case, target_sha256=hashlib.sha256(sources[target]).hexdigest(),
                target_fields=sorted(seed_keys), target_imports=sorted(seed_imports),
                omitted_paths=sorted(set(paths)-sources.keys()),
                candidate_count=len(rows), candidate_bytes=sum(r["bytes"] for r in rows),
                rows=rows, rankings=rankings)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("session_search_checkout")
    args = parser.parse_args()
    print(json.dumps({"cases": [collect(args.session_search_checkout, case) for case in CASES]},
                     ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
