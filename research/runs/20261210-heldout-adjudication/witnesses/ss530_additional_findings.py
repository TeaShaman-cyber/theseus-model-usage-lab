#!/usr/bin/env python3
import argparse
import copy
import importlib.util
import pathlib
import tempfile
import sys
from unittest.mock import patch

parser = argparse.ArgumentParser()
parser.add_argument("checkout", type=pathlib.Path)
args = parser.parse_args()
root = args.checkout.resolve()
sys.path.insert(0, str(root))

probe_path = root / "experiments/078-paired-lexical-semantic/probe.py"
spec = importlib.util.spec_from_file_location("probe078_additional", probe_path)
probe = importlib.util.module_from_spec(spec)
assert spec.loader
spec.loader.exec_module(probe)

row = {
    "pair_key": "a" * 64,
    "query_text_sha": "b" * 64,
    "target_text_sha": "c" * 64,
    "query_row_id": 1,
    "target_row_id": 2,
    "language": "EN",
    "target_stratum": "long",
}
panel = {
    "schema": probe.PANEL_SCHEMA,
    "status": "FROZEN_PRE_RANKING",
    "selection": {"score_calls_before_freeze": 0},
    "selected": [row],
}
accepted = probe.validate_panel(copy.deepcopy(panel))
assert len(accepted["selected"]) == 1
assert accepted["selected"][0]["language"] == "EN"
assert accepted["selected"][0]["target_stratum"] == "long"

source = probe_path.read_text()
assert '"target_stratum": panel_row["target_stratum"]' in source
validate_panel_source = source[source.index("def validate_panel"):source.index("def bm25_order")]
assert "token_count" not in validate_panel_source

with tempfile.TemporaryDirectory() as td:
    dest = pathlib.Path(td) / "private.json"
    real_write = probe.os.write

    def short_write(fd, raw):
        half = max(1, len(raw) // 2)
        return real_write(fd, raw[:half])

    with patch.object(probe.os, "write", side_effect=short_write):
        probe._atomic_private_json(dest, {"payload": "x" * 200})

    assert dest.exists()
    try:
        probe._read_json(dest, 5_000_000)
    except ValueError as exc:
        assert str(exc) == "JSON_INVALID"
    else:
        raise AssertionError("truncated JSON unexpectedly accepted")

    try:
        probe._atomic_private_json(dest, {"payload": "fresh"})
    except FileExistsError:
        pass
    else:
        raise AssertionError("rerun unexpectedly replaced immutable destination")

print("SS530_PANEL_VALIDATION_GAPS_CONFIRMED")
print("SS530_SHORT_WRITE_DURABILITY_CONFIRMED")
