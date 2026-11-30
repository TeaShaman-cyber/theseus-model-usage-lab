"""Offline paired reviewer input and outcome contract (RP-01 through RP-03)."""
import json
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Case:
    revision: str
    diff: str
    evidence: str
    gold: str


def packet(case: Case, mode: str, max_bytes: int) -> bytes:
    """Serialize candidate-visible fields only; reject rather than truncate."""
    if not isinstance(case.revision, str) or not re.fullmatch(r"[0-9a-f]{40}", case.revision):
        raise ValueError("expected exact source revision")
    if not isinstance(case.diff, str) or not case.diff.strip():
        raise ValueError("expected nonempty diff")
    if not isinstance(case.evidence, str) or case.gold not in ("BUG", "CLEAN"):
        raise ValueError("invalid evidence or oracle")
    if mode not in ("raw", "enriched") or type(max_bytes) is not int or max_bytes < 1:
        raise ValueError("invalid packet mode or byte budget")
    fields = {"revision": case.revision, "diff": case.diff}
    if mode == "enriched":
        fields["evidence"] = case.evidence
    data = json.dumps(fields, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    if len(data) > max_bytes:
        raise ValueError("packet exceeds byte budget")
    return data


def evaluate(rows):
    """Count exact labels without treating abstention or malformed output as clean."""
    counts = dict(tp=0, tn=0, fp=0, fn=0, abstained=0, invalid=0)
    labels = {
        ("BUG", "BUG"): "tp", ("CLEAN", "CLEAN"): "tn",
        ("BUG", "CLEAN"): "fn", ("CLEAN", "BUG"): "fp",
    }
    for gold, output in rows:
        if gold not in ("BUG", "CLEAN"):
            raise ValueError("invalid oracle")
        if output == "UNKNOWN":
            counts["abstained"] += 1
        elif output in ("BUG", "CLEAN"):
            counts[labels[gold, output]] += 1
        else:
            counts["invalid"] += 1
    return counts
