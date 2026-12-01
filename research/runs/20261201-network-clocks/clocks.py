"""Finite discrete event model; independent of the socket implementation."""
from itertools import product
import json
from pathlib import Path
import subprocess

TOTAL = 12
HEADER = 6
BODY = 8
IDLE = 4
TERMINAL = {"done": "COMPLETE", "eof": "INCOMPLETE", "reset": "ERROR"}


def phase(start, gap, count, budget, name):
    now = start
    for _ in range(count):
        arrival = now + gap
        # Absolute clocks win a tie, then the phase deadline, then idle.
        cutoff, _, outcome = min((TOTAL, 0, "TOTAL_TIMEOUT"),
                                 (start + budget, 1, name + "_TIMEOUT"),
                                 (now + IDLE, 2, name + "_IDLE"))
        if arrival >= cutoff:
            return outcome, cutoff
        now = arrival
    return None, now


def classify(setup, header_gap, header_count, body_gap, body_count, terminal):
    if setup >= TOTAL:
        return "TOTAL_TIMEOUT", TOTAL
    outcome, now = phase(setup, header_gap, header_count, HEADER, "HEADER")
    if outcome is not None:
        return outcome, now
    outcome, now = phase(now, body_gap, body_count, BODY, "BODY")
    return outcome or TERMINAL[terminal], now


def oracle_rows():
    rows = []
    for s, h, n, b, m, t in product((0, 3, 6, 12), (1, 3, 4, 5), (1, 2, 3),
                                     (1, 3, 4, 5), (1, 2, 3, 5), TERMINAL):
        outcome, at = classify(s, h, n, b, m, t)
        rows.append(dict(setup=s, header_gap=h, header_count=n, body_gap=b,
                         body_count=m, terminal=t, outcome=outcome, at=at))
    return sorted(rows, key=lambda x: tuple(x.values()))


def sql_rows():
    query = Path(__file__).with_name("clocks.sql").read_text()
    return json.loads(subprocess.check_output(
        ["/usr/local/bin/duckdb", "-batch", "-bail", "-json"], input=query, text=True))


if __name__ == "__main__":
    rows = sql_rows()
    if rows != oracle_rows():
        raise SystemExit("independent oracle mismatch")
    print(json.dumps(rows, indent=2))
