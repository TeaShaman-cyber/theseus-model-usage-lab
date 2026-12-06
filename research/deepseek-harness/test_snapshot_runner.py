import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

RUN_DIR = Path(__file__).resolve().parents[1] / "runs" / "20261206-nanogpt-dsh-glm-pr259-snapshot-isolation"
RUNNER_PATH = RUN_DIR / "run.py"
SPEC = importlib.util.spec_from_file_location("snapshot_isolation_runner_tests", RUNNER_PATH)
RUNNER = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = RUNNER
SPEC.loader.exec_module(RUNNER)


class SnapshotFinalizationTests(unittest.TestCase):
    def setUp(self):
        self.old_runtime = RUNNER.RUNTIME
        self.old_base_runtime = RUNNER.BASE_RUNTIME
        self.old_plan = getattr(RUNNER, "PLAN", None)
        self.old_initial = getattr(RUNNER, "_snapshot_initial", None)
        self.old_qa = getattr(RUNNER, "_qa_repo", None)
        self.runtime = Path(tempfile.mkdtemp(prefix="snapshot-finalizer-", dir="/var/tmp"))
        self.output = self.runtime / "live"
        self.output.mkdir()
        self.workspace = Path(tempfile.mkdtemp(prefix="dsh-retained-review-", dir="/var/tmp"))
        self.repo = self.workspace / "repo"
        self.repo.mkdir()
        self.qa = self.workspace / "qa-repo"
        self.qa.mkdir()
        source = b"alpha\nbeta\n"
        (self.repo / "module.py").write_bytes(source)
        self.manifest = {
            "module.py": {
                "bytes": len(source),
                "sha256": hashlib.sha256(source).hexdigest(),
            }
        }
        self.initial = {"module.py": source.decode("utf-8")}
        (self.output / "workspace.json").write_text(json.dumps({
            "path": str(self.workspace),
            "model_snapshot": str(self.repo),
            "qa_copy": str(self.qa),
        }))
        (self.output / "experiment-receipt.json").write_text(json.dumps({
            "status": "COMPLETED",
            "source_unchanged": True,
            "review": {"findings": []},
            "final_text": "{}",
        }))
        RUNNER.RUNTIME = self.runtime
        RUNNER.PLAN = {"source": self.manifest}
        RUNNER._snapshot_initial = self.initial
        RUNNER._qa_repo = self.qa
        self.addCleanup(self.cleanup)

    def cleanup(self):
        RUNNER.RUNTIME = self.old_runtime
        RUNNER.BASE_RUNTIME = self.old_base_runtime
        if self.old_plan is not None:
            RUNNER.PLAN = self.old_plan
        if self.old_initial is not None:
            RUNNER._snapshot_initial = self.old_initial
        if self.old_qa is not None:
            RUNNER._qa_repo = self.old_qa
        shutil.rmtree(self.runtime, ignore_errors=True)
        shutil.rmtree(self.workspace, ignore_errors=True)

    def test_runtime_setup_accepts_only_the_verified_prepared_state(self):
        donor_root = self.runtime / "donor"
        donor_root.mkdir()
        donor = donor_root / "source.git"
        donor.mkdir()
        RUNNER.BASE_RUNTIME = donor_root
        RUNNER.RUNTIME = self.runtime / "prepared-runtime"
        RUNNER.ensure_runtime()
        link = RUNNER.RUNTIME / "source.git"
        self.assertTrue(link.is_symlink())
        self.assertEqual(link.resolve(), donor.resolve())
        (RUNNER.RUNTIME / "start.json").write_text("{}")
        RUNNER.ensure_runtime()
        (RUNNER.RUNTIME / "unexpected.txt").write_text("not allowed")
        with self.assertRaises(FileExistsError):
            RUNNER.ensure_runtime()

    def test_exact_snapshot_keeps_completed_receipt(self):
        result = RUNNER.update_final_receipt(RUNNER)
        self.assertEqual(result["status"], "COMPLETED")
        self.assertTrue(result["source_unchanged"])
        self.assertTrue(result["snapshot_integrity"]["verified"])
        self.assertIn("review", result)
        self.assertEqual(result["qa_copy_path"], str(self.qa))

    def test_extra_bytecode_forces_durable_incomplete_receipt(self):
        cache = self.repo / "__pycache__"
        cache.mkdir()
        (cache / "module.pyc").write_bytes(b"\xffbinary")
        result = RUNNER.update_final_receipt(RUNNER)
        self.assertEqual(result["status"], "INCOMPLETE")
        self.assertEqual(result["failure"], "snapshot_integrity")
        self.assertFalse(result["source_unchanged"])
        self.assertEqual(
            result["snapshot_integrity"]["details"]["extra_files"],
            ["__pycache__/module.pyc"],
        )
        self.assertNotIn("review", result)
        self.assertNotIn("final_text", result)
        saved = json.loads((self.output / "experiment-receipt.json").read_bytes())
        self.assertEqual(saved["status"], "INCOMPLETE")
        validation = json.loads((self.output / "snapshot-validation.json").read_bytes())
        self.assertEqual(validation["reason"], "snapshot_integrity")


if __name__ == "__main__":
    unittest.main()
