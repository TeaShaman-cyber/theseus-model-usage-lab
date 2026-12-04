"""Pure descriptive reporting for verified experiment observations.

No inference, remote writes, cleanup, or semantic finding adjudication.
The caller remains responsible for source and provider receipt custody.
"""

import argparse
import hashlib
import json
import math
from pathlib import Path
import re


IDENTITY = ("prompt_sha256", "source_sha256")
DIMENSIONS = ("case", "arm", "profile")
TOKENS = ("prompt_tokens", "completion_tokens", "reasoning_tokens", "total_tokens")
METRICS = (*TOKENS, "seconds")
STATUSES = ("COMPLETE", "INCOMPLETE")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def canonical(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=False, allow_nan=False)


def index(rows, name):
    require(isinstance(rows, list), f"{name} must be a list")
    result = {}
    for row in rows:
        require(isinstance(row, dict), f"{name} row must be an object")
        key = row.get("id")
        require(isinstance(key, str) and bool(key.strip()), "invalid observation id")
        require(key not in result, f"duplicate {name} id")
        result[key] = row
    return result


def validate_measurements(row):
    usage = row["usage"]
    require(usage is None or isinstance(usage, dict), "invalid usage")
    usage = usage or {}
    require(set(usage) <= set(TOKENS), "unexpected usage metric")
    values = {key: usage.get(key) for key in TOKENS}
    for value in values.values():
        require(
            value is None or (type(value) is int and value >= 0), "invalid token count"
        )
    prompt, completion, reasoning, total = (values[key] for key in TOKENS)
    if prompt is not None and completion is not None and total is not None:
        require(prompt + completion == total, "inconsistent token total")
    if reasoning is not None and completion is not None:
        require(reasoning <= completion, "reasoning exceeds completion")
    seconds = row["seconds"]
    if seconds is not None:
        require(type(seconds) in (int, float) and seconds >= 0, "invalid duration")
        try:
            require(math.isfinite(seconds), "invalid duration")
        except OverflowError as exc:
            raise ValueError("invalid duration") from exc
    return {**values, "seconds": seconds}


def validate_inputs(data):
    """Match normalized receipts to their plan; retain absent observations."""
    require(
        isinstance(data, dict) and set(data) == {"plan", "observations"},
        "invalid report input",
    )
    plan = index(data["plan"], "plan")
    observations = index(data["observations"], "observation")
    require(set(observations) <= set(plan), "unknown observation")
    rows = []
    for key, pin in sorted(plan.items()):
        require(set(pin) == {"id", *IDENTITY, *DIMENSIONS}, "invalid plan fields")
        for field in IDENTITY:
            require(
                isinstance(pin[field], str)
                and re.fullmatch("[0-9a-f]{64}", pin[field]),
                "invalid identity digest",
            )
        for field in DIMENSIONS:
            require(
                isinstance(pin[field], str) and bool(pin[field].strip()),
                "invalid grouping dimension",
            )
        row = observations.get(key)
        if row is None:
            rows.append({**pin, "status": "UNRECORDED", "metrics": None})
            continue
        require(
            set(row) == {"id", *IDENTITY, "status", "usage", "seconds"},
            "invalid observation fields",
        )
        require(
            all(row[k] == pin[k] for k in IDENTITY), "observation identity mismatch"
        )
        require(row["status"] in STATUSES, "invalid terminal status")
        rows.append(
            {**pin, "status": row["status"], "metrics": validate_measurements(row)}
        )
    return rows


def metric_total(recorded, name):
    values = [row["metrics"][name] for row in recorded]
    known = [value for value in values if value is not None]
    total = sum(known) if known else None
    if name == "seconds" and total is not None:
        try:
            require(math.isfinite(total), "duration sum overflow")
        except OverflowError as exc:
            raise ValueError("duration sum overflow") from exc
        total = round(total, 6)
    return {"sum": total, "measured": len(known), "unknown": len(values) - len(known)}


def summarize(rows):
    """Aggregate only normalized rows; unknown usage is not zero."""
    recorded = [row for row in rows if row["status"] != "UNRECORDED"]
    return {
        "counts": {
            "planned": len(rows),
            "recorded": len(recorded),
            "complete": sum(row["status"] == "COMPLETE" for row in recorded),
            "incomplete": sum(row["status"] == "INCOMPLETE" for row in recorded),
            "unrecorded": len(rows) - len(recorded),
        },
        "metrics": {name: metric_total(recorded, name) for name in METRICS},
    }


def build_report(data):
    rows = validate_inputs(data)
    groups = {}
    for row in rows:
        groups.setdefault((row["profile"], row["arm"]), []).append(row)
    return {
        "schema": "theseus.review-observation-summary.v1",
        "normalized_sha256": hashlib.sha256(canonical(rows).encode()).hexdigest(),
        **summarize(rows),
        "unrecorded_ids": [row["id"] for row in rows if row["status"] == "UNRECORDED"],
        "groups": [
            {"profile": profile, "arm": arm, **summarize(members)}
            for (profile, arm), members in sorted(groups.items())
        ],
    }


def verify_report(data, report):
    require(
        canonical(build_report(data)) == canonical(report), "report differs from replay"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("validate", "summarize", "verify"):
        command = commands.add_parser(name)
        command.add_argument("input", type=Path)
        if name == "verify":
            command.add_argument("report", type=Path)
    args = parser.parse_args()
    data = json.loads(args.input.read_text())
    if args.command == "validate":
        print(canonical(validate_inputs(data)))
    elif args.command == "summarize":
        print(canonical(build_report(data)))
    else:
        verify_report(data, json.loads(args.report.read_text()))
        print("REPORT_READBACK_PASS")


if __name__ == "__main__":
    main()
