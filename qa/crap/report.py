"""Advisory risk report using Crapper and Coverage.py LCOV.

Methodology reference: theseus-session-search-lab qa/crap at 6e19f11.
Only tracked reviewer Python modules are in scope; no JS or fixture scoring.
"""
import argparse
import json
from pathlib import Path
import subprocess

from crapper.coverage import parse_lcov
from crapper.crap import crap_score
from crapper.languages import functions_in_file

SCOPE = "research/deepseek-harness/"


def measured_points(unit, record):
    if record is None:
        return None
    for kind, points in (("branch", record.branches), ("line", record)):
        hits, count = 0, 0
        for line, (covered, total) in points.items():
            if unit.start_line <= line <= unit.end_line:
                hits += covered
                count += total
        if count:
            return kind, hits, count
    return None


def describe(unit, record):
    row = {
        "path": unit.path, "name": unit.name, "namespace": unit.namespace,
        "start_line": unit.start_line, "end_line": unit.end_line,
        "complexity": unit.complexity, "coverage_kind": None, "covered": None,
        "total": None, "coverage_pct": None, "crap": None,
        "reason": "missing measured points",
    }
    measured = measured_points(unit, record)
    if measured is not None:
        kind, hits, count = measured
        percentage = 100 * hits / count
        row.update(coverage_kind=kind, covered=hits, total=count,
                   coverage_pct=round(percentage, 4),
                   crap=round(crap_score(unit.complexity, percentage), 4), reason=None)
    return row


def tracked_modules():
    tracked = subprocess.check_output(["git", "ls-files", "-z"], text=True).split("\0")
    return [p for p in tracked if p.startswith(SCOPE) and p.endswith(".py")
            and not Path(p).name.startswith("test_")]


def build_report(lcov):
    records = parse_lcov(lcov)
    rows = []
    for path in tracked_modules():
        units = functions_in_file("python", Path(path).read_text(), path, str(Path.cwd()))
        rows.extend(describe(unit, records.get(path)) for unit in units)
    rows.sort(key=lambda r: (r["crap"] is None, -(r["crap"] or 0), r["path"], r["start_line"]))
    return {
        "schema": "reviewer-crap-v1",
        "source_sha": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "scope": "unit tests only; branch coverage preferred, line fallback",
        "summary": {
            "units": len(rows),
            "unknown": sum(r["crap"] is None for r in rows),
            "above_30": sum(r["crap"] is not None and r["crap"] > 30 for r in rows),
        },
        "rows": rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lcov", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    report = build_report(args.lcov.read_text())
    args.out.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    print(json.dumps(report["summary"], sort_keys=True))


if __name__ == "__main__":
    main()
