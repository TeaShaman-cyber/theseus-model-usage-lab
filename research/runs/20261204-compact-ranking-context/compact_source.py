"""Exact function excerpts for the fixed reporting-context calibration."""
import ast
import hashlib
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "20261204-context-selection-calibration"))
from study import fields


def excerpt(raw, keys):
    source = raw.decode("utf-8")
    lines = source.splitlines()
    tree = ast.parse(source)
    ranges = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and keys & fields(node, constructors=True):
            start = min([node.lineno] + [n.lineno for n in node.decorator_list])
            ranges.append([start, node.end_lineno])
    mode = "matching_functions"
    if not ranges:
        mode = "full_no_match"
        ranges = [[1, len(lines)]] if lines else []
    omitted, text = [], []
    cursor = 1
    for start, end in ranges:
        if cursor < start:
            omitted.append([cursor, start - 1])
            text.append(f"[Original lines {cursor}-{start - 1} omitted]")
        text.extend(f"{i:04d} | {lines[i-1]}" for i in range(start, end + 1))
        cursor = end + 1
    if cursor <= len(lines):
        omitted.append([cursor, len(lines)])
        text.append(f"[Original lines {cursor}-{len(lines)} omitted]")
    return {"mode": mode, "ranges": ranges, "omitted": omitted,
            "source_sha256": hashlib.sha256(raw).hexdigest(),
            "source_bytes": len(raw), "retained_source_bytes": sum(
                len(line.encode("utf-8")) for start, end in ranges
                for line in source.splitlines(keepends=True)[start-1:end]),
            "text": "\n".join(text)}
