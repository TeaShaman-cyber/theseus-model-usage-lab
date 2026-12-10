import importlib.util
import json
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
MODULE = HERE / "cohort_live.py"

class CohortLiveContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("cohort_live", MODULE)
        cls.mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.mod)

    def test_frozen_policy_is_deepseek_native_and_common_to_all_cases(self):
        p = self.mod.runtime_policy()
        self.assertEqual(p["provider"], "nanogpt")
        self.assertEqual(p["model"], "deepseek/deepseek-v4.1-flash-1017:thinking")
        self.assertEqual(p["output_cap"], 65536)
        self.assertEqual(p["phase_caps"], [20, 12])
        self.assertEqual(p["reasoning_effort"], "low")
        self.assertEqual(p["context_window"], 1048576)
        self.assertEqual(p["node_dir"], "/opt/node-v24.20.0-linux-x64/bin")
        self.assertEqual(
            p["dsh_binary"],
            "/opt/theseus-reviewer-dsh-0.2.2-rc.5/node_modules/.bin/dsh",
        )

    def test_case_lookup_comes_only_from_frozen_manifest(self):
        case = self.mod.case_config("ss-pr530-f1d377b8")
        self.assertEqual(case["base_sha"], "eded23c43e0a62613d01441e637e6278d74fd26d")
        self.assertEqual(case["reviewed_sha"], "f1d377b8e56dfda12c69732cf0382f1589ae0e89")
        with self.assertRaises(KeyError):
            self.mod.case_config("invented-case")

    def test_clean_budget_stop_requires_exact_recoverable_boundary(self):
        row = {
            "stop_reason": "request_budget_exhausted",
            "wire_verified": True,
            "source_unchanged": True,
            "subscription_verified": True,
            "no_conflicting_reported_cost": True,
            "native_completed": False,
            "recovery": {"disposition": "NO_FINAL_LOCAL"},
            "turns": [{
                "http": 200,
                "stream_done": True,
                "downstream_delivery": "WRITTEN",
                "truncated": False,
                "transport_error_class": None,
            }],
        }
        self.assertTrue(self.mod.clean_budget_stop(row))
        for key, bad in (
            ("stop_reason", "provider_error"),
            ("wire_verified", False),
            ("source_unchanged", False),
            ("subscription_verified", False),
            ("no_conflicting_reported_cost", False),
            ("native_completed", True),
        ):
            changed = json.loads(json.dumps(row))
            changed[key] = bad
            self.assertFalse(self.mod.clean_budget_stop(changed))
        changed = json.loads(json.dumps(row))
        changed["turns"][0]["stream_done"] = False
        self.assertFalse(self.mod.clean_budget_stop(changed))

    def test_telemetry_failure_is_advisory(self):
        class Boom:
            pass
        old = self.mod.finish_attempt
        try:
            def fail(*args, **kwargs):
                raise OSError("collector unavailable")
            self.mod.finish_attempt = fail
            row = self.mod.safe_telemetry(Boom(), {"status": "COMPLETED"})
            self.assertEqual(row, {"status": "UNAVAILABLE", "error": "OSError"})
        finally:
            self.mod.finish_attempt = old

    def test_launcher_uses_one_current_harness_root_and_no_old_experiment_imports(self):
        text = MODULE.read_text()
        self.assertIn("research/deepseek-harness", text)
        self.assertNotIn("context-trajectory-v1", text)
        self.assertNotIn("20261209-reviewer-lifecycle", text)
        self.assertNotIn("diff-qualified", text)
        self.assertNotIn("from subscription import", text)
        self.assertNotIn("from courtesy import", text)

if __name__ == "__main__":
    unittest.main()
