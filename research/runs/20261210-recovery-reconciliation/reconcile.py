"""Classify immutable, single-effect fixture evidence; never perform operations."""
from collections import Counter
import json
from pathlib import Path

RECEIPTS = ("absent", "unbound", "matched", "mismatch")
BASE = Path(__file__).resolve().parent.parent / "20261210-crash-effect-ledger"

def classify(count, authoritative_complete, receipt, terminal):
    """Authority includes currentness, coverage, scope and identity of the observation."""
    if (type(authoritative_complete) is not bool or receipt not in RECEIPTS
            or (terminal is not None and type(terminal) is not bool)
            or (count is not None and (type(count) is not int or count < 0))
            or (authoritative_complete and count is None)):
        raise ValueError("invalid evidence")
    if not authoritative_complete:
        return "UNKNOWN"
    if count > 1:
        return "DUPLICATE"
    if receipt == "mismatch" or (count == 0 and receipt == "matched"):
        return "CONFLICT"
    if count == 0:
        return "NOT_APPLIED"
    if receipt == "matched" and terminal is True:
        return "RECONCILED"
    return "APPLIED_UNRECONCILED"

def analyze():
    """Retrospective ledger prefixes, not new experiments or live observations."""
    result = []
    for version in ("014", "015"):
        for line in (BASE / f"freehand-{version}.jsonl").read_text().splitlines():
            row = json.loads(line)
            ledger = row["ledger"]
            # Exact fixture operation and attempt ordering; each trial has its own ledger.
            if (not ledger or any(type(e["applied"]) is not bool for e in ledger)
                    or {e["operation"] for e in ledger} != {"synthetic-operation-1"}
                    or [e["attempt"] for e in ledger] != list(range(1, len(ledger) + 1))
                    or len(ledger) != row["destination_attempts"]
                    or sum(e["applied"] for e in ledger) != row["applied_effects"]):
                raise ValueError("inconsistent historical fixture")
            exit_code = row["resume_exit"] if row["resume_exit"] is not None else row["initial_exit"]
            last = row["decisions"][-1]
            terminal = exit_code == 0 and last["decision"] == "stop"
            receipt = "unbound" if last.get("receipt_visible") is True else "absent"
            result.append(dict(version=version, scenario=row["scenario"], trial=row["trial"],
                               phase="final", count=row["applied_effects"], receipt=receipt,
                               terminal=terminal, status=classify(row["applied_effects"], True,
                                                                  receipt, terminal)))
            if row["scenario"] in ("crash", "dedup"):
                if not (row["same_session_verified"] and row["warmup_completed"]
                        and row["persisted_receipt_before_resume"] is False
                        and row["initial_exit"] == 73 and ledger[0]["applied"]):
                    raise ValueError("historical cut not established")
                result.append(dict(version=version, scenario=row["scenario"], trial=row["trial"],
                                   phase="retrospective_prefix", count=1, receipt="absent",
                                   terminal=False, status=classify(1, True, "absent", False)))
    return result

if __name__ == "__main__":
    rows = analyze()
    counts = {phase: dict(Counter(r["status"] for r in rows if r["phase"] == phase))
              for phase in ("final", "retrospective_prefix")}
    print(json.dumps({"counts": counts, "observations": rows}, indent=2, sort_keys=True))
