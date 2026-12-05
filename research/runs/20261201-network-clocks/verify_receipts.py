"""Independent checks of the archived bounded model and socket observations."""
from collections import Counter
import hashlib
import json
from pathlib import Path

from clocks import oracle_rows, sql_rows
from test_attempt import DATA, DONE

EXPECTED = {
    ("body-timeout", False, None): ("BODY_TIMEOUT", DATA, .12, .30),
    ("body-idle", False, None): ("BODY_IDLE", DATA, .08, .25),
    ("normal", False, None): ("COMPLETE", DATA + DONE, 0, .30),
    ("early-eof", False, None): ("INCOMPLETE", DATA, 0, .30),
    ("header-drip", False, None): ("HEADER_TIMEOUT", b"", .15, .29),
    ("header-idle", False, None): ("HEADER_IDLE", b"", .08, .25),
    ("body-after-header", False, None): ("COMPLETE", DATA + DONE, .25, .65),
    ("shared", False, .24): ("TOTAL_TIMEOUT", DATA, .24, .40),
    ("header-drip", False, .12): ("TOTAL_TIMEOUT", b"", .12, .29),
    ("header-drip", True, None): ("HEADER_TIMEOUT", b"", .15, .35),
    ("body-after-header", True, None): ("COMPLETE", DATA + DONE, .25, .65),
    ("shared", True, .30): ("TOTAL_TIMEOUT", DATA, .30, .48),
}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def require(condition, label):
    if not condition:
        raise ValueError(label)


def verify_witness(row):
    key = row["case"], row["tls"], row["options"].get("total")
    outcome, raw, low, high = EXPECTED[key]
    require(row["outcome"] == outcome, f"outcome {key}")
    require(row["done"] == (outcome == "COMPLETE"), f"terminal {key}")
    require(row["bytes"] == len(raw) and row["sha256"] == digest(raw), f"custody {key}")
    require(low - .01 <= row["seconds"] < high, f"elapsed {key}")
    return key


def verify(path, model):
    record = json.loads(path.read_text())
    encoded = json.dumps(model, sort_keys=True, separators=(",", ":")).encode()
    require(len(model) == record["model_count"] == 2304, "model count")
    require(record["model_sha256"] == digest(encoded), "model digest")
    require(record["counts"] == Counter(r["outcome"] for r in model), "model counts")
    require(record["tests"] == 13, "test count")
    keys = [verify_witness(row) for row in record["witnesses"]]
    require(len(keys) == len(EXPECTED) and set(keys) == set(EXPECTED), "witness coverage")
    print(f"{path.name}: 12/12 socket witnesses, 2304/2304 model rows")


if __name__ == "__main__":
    rows = oracle_rows()
    require(rows == sql_rows(), "independent model mismatch")
    for filename in ("main-receipt.json", "reviewer-receipt.json"):
        verify(Path(filename), rows)
