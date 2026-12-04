"""Offline reporting contracts, using only synthetic experiment observations."""

import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from report_summary import build_report, validate_inputs, verify_report


def fixture():
    plan = [
        {
            "id": "p1",
            "case": "sample",
            "arm": "base",
            "profile": "low",
            "prompt_sha256": "a" * 64,
            "source_sha256": "c" * 64,
        },
        {
            "id": "p2",
            "case": "sample",
            "arm": "context",
            "profile": "low",
            "prompt_sha256": "b" * 64,
            "source_sha256": "c" * 64,
        },
        {
            "id": "p3",
            "case": "control",
            "arm": "base",
            "profile": "low",
            "prompt_sha256": "d" * 64,
            "source_sha256": "e" * 64,
        },
        {
            "id": "p4",
            "case": "control",
            "arm": "context",
            "profile": "low",
            "prompt_sha256": "f" * 64,
            "source_sha256": "e" * 64,
        },
    ]
    rows = [
        {
            "id": "p1",
            "prompt_sha256": "a" * 64,
            "source_sha256": "c" * 64,
            "status": "COMPLETE",
            "usage": {
                "prompt_tokens": 10,
                "completion_tokens": 20,
                "total_tokens": 30,
                "reasoning_tokens": 15,
            },
            "seconds": 2.5,
        },
        {
            "id": "p2",
            "prompt_sha256": "b" * 64,
            "source_sha256": "c" * 64,
            "status": "INCOMPLETE",
            "usage": {"total_tokens": 8},
            "seconds": None,
        },
        {
            "id": "p3",
            "prompt_sha256": "d" * 64,
            "source_sha256": "e" * 64,
            "status": "COMPLETE",
            "usage": None,
            "seconds": 0.0,
        },
    ]
    return {"plan": plan, "observations": rows}


class ReportingTests(unittest.TestCase):
    def test_denominators_include_incomplete_and_unrecorded(self):
        report = build_report(fixture())
        self.assertEqual(
            report["counts"],
            {
                "planned": 4,
                "recorded": 3,
                "complete": 2,
                "incomplete": 1,
                "unrecorded": 1,
            },
        )
        self.assertEqual(report["unrecorded_ids"], ["p4"])

    def test_missing_usage_is_not_zero_and_failures_are_counted(self):
        report = build_report(fixture())
        self.assertEqual(
            report["metrics"]["total_tokens"], {"sum": 38, "measured": 2, "unknown": 1}
        )
        self.assertEqual(
            report["metrics"]["seconds"], {"sum": 2.5, "measured": 2, "unknown": 1}
        )
        self.assertEqual(
            report["metrics"]["reasoning_tokens"],
            {"sum": 15, "measured": 1, "unknown": 2},
        )
        context = next(x for x in report["groups"] if x["arm"] == "context")
        self.assertEqual(
            context["metrics"]["reasoning_tokens"],
            {"sum": None, "measured": 0, "unknown": 1},
        )

    def test_duplicate_and_unknown_observations_rejected(self):
        for row in (
            fixture()["observations"][0],
            dict(fixture()["observations"][0], id="absent"),
        ):
            data = fixture()
            data["observations"].append(row)
            with self.assertRaises(ValueError):
                validate_inputs(data)
        data = fixture()
        data["plan"].append(data["plan"][0])
        with self.assertRaises(ValueError):
            validate_inputs(data)

    def test_mismatched_identity_rejected(self):
        for key in ("prompt_sha256", "source_sha256"):
            data = fixture()
            data["observations"][0][key] = "0" * 64
            with self.assertRaises(ValueError):
                validate_inputs(data)

    def test_invalid_measurements_rejected(self):
        for key, value in (
            ("total_tokens", True),
            ("total_tokens", -1),
            ("total_tokens", 29),
            ("reasoning_tokens", 21),
        ):
            data = fixture()
            data["observations"][0]["usage"][key] = value
            with self.assertRaises(ValueError):
                validate_inputs(data)
        for seconds in (True, -1, float("nan"), float("inf")):
            data = fixture()
            data["observations"][0]["seconds"] = seconds
            with self.assertRaises(ValueError):
                validate_inputs(data)

    def test_repeatable_order_and_no_input_mutation(self):
        data = fixture()
        original = copy.deepcopy(data)
        expected = build_report(data)
        self.assertEqual(data, original)
        data["observations"].reverse()
        data["plan"].reverse()
        self.assertEqual(build_report(data), expected)

    def test_empty_observations_keep_unknown_totals(self):
        data = fixture()
        data["observations"] = []
        report = build_report(data)
        self.assertEqual(report["counts"]["unrecorded"], 4)
        self.assertEqual(
            report["metrics"]["total_tokens"],
            {"sum": None, "measured": 0, "unknown": 0},
        )

    def test_nonterminal_status_is_not_a_terminal_observation(self):
        data = fixture()
        data["observations"][0]["status"] = "RUNNING"
        with self.assertRaises(ValueError):
            validate_inputs(data)

    def test_duration_sum_out_of_range(self):
        data = fixture()
        for row in data["observations"]:
            row["seconds"] = 10**308
        with self.assertRaises(ValueError):
            build_report(data)

    def test_archived_matched_synthesis_preserves_usage_totals(self):
        archive = (
            Path(__file__).resolve().parents[1]
            / "runs/20261203-review-synthesis/matched-analysis.json"
        )
        evidence = json.loads(archive.read_text())
        data = {"plan": [], "observations": []}
        for pair in evidence["pairs"]:
            for model in ("super", "lightning"):
                pin = {
                    "id": "/".join((pair["cohort"], pair["case"], model)),
                    "case": pair["case"],
                    "arm": "matched",
                    "profile": model,
                    "source_sha256": pair["source_sha256"],
                    "prompt_sha256": pair["prompt_sha256"],
                }
                data["plan"].append(pin)
                v = pair[model]
                data["observations"].append(
                    {
                        **{k: pin[k] for k in ("id", "source_sha256", "prompt_sha256")},
                        "status": "COMPLETE",
                        "seconds": v["seconds"],
                        "usage": {
                            "prompt_tokens": v["prompt"],
                            "completion_tokens": v["tokens"] - v["prompt"],
                            "reasoning_tokens": v["reasoning"],
                            "total_tokens": v["tokens"],
                        },
                    }
                )
        report = build_report(data)
        self.assertEqual(report["counts"]["complete"], 100)
        for group in report["groups"]:
            expected = evidence["matched"]["totals"][group["profile"]]
            for metric, old in (
                ("total_tokens", "tokens"),
                ("prompt_tokens", "prompt"),
                ("reasoning_tokens", "reasoning"),
                ("seconds", "seconds"),
            ):
                self.assertEqual(group["metrics"][metric]["sum"], expected[old])
            self.assertEqual(group["counts"]["complete"], 50)

    def test_cli_separate_validation_calculation_and_readback(self):
        module = Path(__file__).with_name("report_summary.py")
        with tempfile.TemporaryDirectory() as directory:
            inputs = Path(directory) / "input.json"
            report = Path(directory) / "report.json"
            original = json.dumps(fixture())
            inputs.write_text(original)
            cmd = [sys.executable, "-B", str(module)]
            validated = subprocess.check_output(
                cmd + ["validate", str(inputs)], text=True
            )
            self.assertEqual(len(json.loads(validated)), 4)
            self.assertFalse(report.exists())
            generated = subprocess.check_output(
                cmd + ["summarize", str(inputs)], text=True
            )
            self.assertFalse(report.exists())
            report.write_text(generated)
            self.assertEqual(
                subprocess.check_output(
                    cmd + ["verify", str(inputs), str(report)], text=True
                ).strip(),
                "REPORT_READBACK_PASS",
            )
            self.assertEqual(inputs.read_text(), original)
            self.assertEqual(report.read_text(), generated)

    def test_readback_rejects_changed_report(self):
        data = fixture()
        report = build_report(data)
        verify_report(data, report)
        report["counts"]["complete"] = 3
        with self.assertRaises(ValueError):
            verify_report(data, report)


if __name__ == "__main__":
    unittest.main()
