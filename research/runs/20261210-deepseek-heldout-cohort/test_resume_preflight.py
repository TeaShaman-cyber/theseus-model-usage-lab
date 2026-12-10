import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
MODULE = HERE / "resume_preflight.py"

class ResumePreflightTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("resume_preflight", MODULE)
        cls.mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.mod)

    def fixture(self, root):
        state = root / "state"
        state.mkdir()
        retained = root / "retained"
        retained.mkdir(mode=0o700)
        phase1 = state / "phase1"
        phase1.mkdir()
        result = {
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
        (phase1 / "result.json").write_text(json.dumps(result))
        import hashlib
        digest = hashlib.sha256((phase1 / "result.json").read_bytes()).hexdigest()
        (state / "checkpoint.json").write_text(json.dumps({"phase1_sha256": digest}))
        (state / "runtime.json").write_text(json.dumps({"root": str(retained)}))
        return state, retained

    def test_repairs_only_clean_pre_dispatch_resume_boundary(self):
        with tempfile.TemporaryDirectory() as td:
            state, retained = self.fixture(Path(td))
            receipt = self.mod.repair_state(state, "fixture")
            self.assertEqual(oct(retained.stat().st_mode & 0o777), "0o755")
            self.assertEqual(receipt["before_mode"], "0700")
            self.assertEqual(receipt["after_mode"], "0755")
            self.assertEqual(receipt["provider_requests_before_repair"], 0)

    def test_repairs_empty_patch_write_preflight_without_hiding_state(self):
        with tempfile.TemporaryDirectory() as td:
            state, retained = self.fixture(Path(td))
            patch = retained / "review.patch.yml"
            patch.write_text("old relay port")
            patch.chmod(0o444)
            phase2 = state / "phase2"
            (phase2 / "turns").mkdir(parents=True)
            receipt = self.mod.repair_patch_write_state(state, "fixture")
            self.assertEqual(oct(retained.stat().st_mode & 0o777), "0o755")
            self.assertEqual(oct(patch.stat().st_mode & 0o777), "0o644")
            self.assertFalse(phase2.exists())
            self.assertTrue((state / "preflight-failures" / "phase2-patch-write-01").is_dir())
            self.assertEqual(receipt["provider_requests_before_repair"], 0)

    def test_patch_write_repair_refuses_any_provider_request(self):
        with tempfile.TemporaryDirectory() as td:
            state, retained = self.fixture(Path(td))
            patch = retained / "review.patch.yml"
            patch.write_text("old relay port")
            patch.chmod(0o444)
            turn = state / "phase2" / "turns" / "x"
            turn.mkdir(parents=True)
            (turn / "provider-request.json").write_text("{}")
            with self.assertRaises(ValueError):
                self.mod.repair_patch_write_state(state, "fixture")

    def test_combined_preflight_repairs_known_resume_permissions_before_phase2(self):
        with tempfile.TemporaryDirectory() as td:
            state, retained = self.fixture(Path(td))
            patch = retained / "review.patch.yml"
            patch.write_text("phase1 relay port")
            patch.chmod(0o444)
            receipt = self.mod.repair_combined_state(state, "fixture")
            self.assertEqual(oct(retained.stat().st_mode & 0o777), "0o755")
            self.assertEqual(oct(patch.stat().st_mode & 0o777), "0o644")
            self.assertFalse((state / "phase2").exists())
            self.assertEqual(receipt["provider_requests_before_repair"], 0)

    def test_refuses_after_phase2_state_exists(self):
        with tempfile.TemporaryDirectory() as td:
            state, _ = self.fixture(Path(td))
            (state / "phase2").mkdir()
            with self.assertRaises(ValueError):
                self.mod.repair_state(state, "fixture")

if __name__ == "__main__":
    unittest.main()
