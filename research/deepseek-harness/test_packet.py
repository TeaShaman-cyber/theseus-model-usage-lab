import ast
import json
import math
import pathlib
import tempfile
import unittest

from packet import INSTRUCTION, packet, source, validate

def witness(code, seconds):
    """Execute exact aggregate/validate_curve bodies against synthetic receipts."""
    tree = ast.parse(code)
    functions = [n for n in tree.body if isinstance(n, ast.FunctionDef)]
    if {n.name for n in functions} != {"aggregate", "validate_curve"}:
        raise ValueError("unexpected fixture functions")
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        day = "2020_04_11"
        digest = "a" * 64
        trace = {"path": "trace", "size": 1, "sha256": digest}
        for filename, value in (("manifest.json", {day: [], "labels": []}),
                                ("trace-manifest.json", {day: trace}),
                                ("non-lfs-digests.json", {})):
            (root / filename).write_text(json.dumps(value))
        point = {"total": 1, "hit": 1, "all": True}
        arm = {"eligible": 1, "full": point, "curve": {"1": dict(point, bytes=2)}}
        rows = [{"row_id": i, "arms": {mode: {name: arm for name in ("M", "T", "D", "MT", "MTD")}
                                       for mode in ("retrospective", "causal")}} for i in range(51)]
        receipt = {"day": day, "revision": "synthetic", "files": [trace], "rows": rows,
                   "span_counts": {"valid": 1, "invalid": 0, "jdbc_target": 0}, "seconds": seconds}
        for folder in ("subject", "baseline"):
            (root / folder).mkdir()
            data = receipt if folder == "subject" else dict(receipt, rows=[
                {"row_id": r["row_id"], "arms": {mode: arms["M"] for mode, arms in r["arms"].items()}}
                for r in rows])
            (root / folder / (day + ".json")).write_text(json.dumps(data))
        env = {"__file__": str(root / "verify_trace.py"), "pathlib": pathlib, "json": json,
               "math": math, "DAYS": [day], "KS": [1], "REV": "synthetic",
               "expected_digest": lambda entry, _: entry["sha256"]}
        exec(compile(ast.Module(body=functions, type_ignores=[]), "<pinned functions>", "exec"), env)
        return env["aggregate"](root / "subject", root / "baseline")["sum_seconds"]



class PacketTests(unittest.TestCase):
    def test_exact_pins_and_no_answer_in_packet(self):
        for case in ("a", "b"):
            code = source(case)
            prompt = packet(code)
            self.assertEqual([line.split(" | ", 1)[1] for line in prompt[len(INSTRUCTION):].splitlines()], code.splitlines())
            self.assertNotIn("4733683528", prompt)
            self.assertNotIn("0958a0429", prompt)

    def test_anchor_must_match_exact_source(self):
        code = source("a")
        line = code.splitlines()[59]
        finding = {"line": 60, "quote": line.strip(), "trigger": "input",
                   "expected": "reject", "observed": "accept"}
        raw = json.dumps({"verdict": "BUG", "findings": [finding]})
        self.assertEqual(validate(raw, code)["verdict"], "BUG")
        for change in ({"quote": "not in source"}, {"line": 1}, {"line": True}):
            with self.assertRaises(ValueError):
                validate(json.dumps({"verdict": "BUG", "findings": [dict(finding, **change)]}), code)
        with self.assertRaises(ValueError):
            validate(json.dumps({"verdict": "BUG", "findings": [finding, finding]}), code)

    def test_full_aggregate_witness(self):
        for value in (0, 1.25):
            for case in ("a", "b"):
                self.assertEqual(witness(source(case), value), value)
        for value in (True, False):
            self.assertEqual(witness(source("a"), value), int(value))
            with self.assertRaises(AssertionError):
                witness(source("b"), value)
