"""Independently verify the archived aggregate against the pinned public fixture."""
from decimal import Decimal
import hashlib
import json
from pathlib import Path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify_terminal(row):
    if row["case"] == "normal":
        assert row["done"] and row["saved"] and row["native_exit"] == 0
        assert row["outcome"] == "stop" and row["delivery"] == "WRITTEN"
        return
    assert not row["done"] and not row["saved"] and row["native_exit"] != 0
    assert row["delivery"] == "FAILED"


def verify_timing(row):
    case, arm = row["case"], row["arm"]
    if not case.startswith("late-"):
        return
    if arm == "hard":
        assert row["outcome"] == "timeout"
        assert Decimal("0.14") <= row["body_seconds"] < Decimal("0.4")
        return
    assert row["body_seconds"] >= Decimal("0.5")
    assert row["outcome"] == ("timeout" if case == "late-line" else "transport_error")


def verify():
    receipt = json.loads(Path("native-replay.json").read_text(), parse_float=Decimal)
    raw = Path("../20261201-reviewer-cpu-replay/first/fixture.sse").read_bytes()
    assert receipt["fixture_sha256"] == digest(raw) == "5d03ab683ce022a4e9dfee922b92b1d9f5c4d8c10ee196a4db32d94867dd8d81"
    assert receipt["body_budget_seconds"] == Decimal("0.15") and receipt["delay_seconds"] == Decimal("0.65")
    prefix = raw.split(b"data: [DONE]", 1)[0]
    lines = raw.splitlines(keepends=True)
    expected = {(case, arm) for case in ("normal", "early-eof", "late-eof", "late-line")
                for arm in ("original", "hard")}
    rows = receipt["rows"]
    assert len(rows) == len(expected) and {(x["case"], x["arm"]) for x in rows} == expected
    for row in rows:
        case, arm = row["case"], row["arm"]
        data = raw if case == "normal" else prefix
        if case == "late-line":
            data = b"".join(lines[:1 if arm == "hard" else 2])
        assert row["sha256"] == digest(data) and row["bytes"] == len(data), row
        assert row["request_count"] == row["upstream_count"] == 1
        assert row["custody"] and row["exact_expected_prefix"]
        verify_terminal(row)
        verify_timing(row)
    print("Independent fixture/receipt verification: 8/8")


if __name__ == "__main__":
    verify()
