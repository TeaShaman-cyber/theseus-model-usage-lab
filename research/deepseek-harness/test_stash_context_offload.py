"""Security-boundary tests for the offline Stash/DSH evidence replay."""

import contextlib
import hashlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

RUN_DIR = (
    Path(__file__).resolve().parents[1] / "runs" / "20261206-stash-context-offload"
)
COMPARE_PATH = RUN_DIR / "compare.py"
SPEC = importlib.util.spec_from_file_location(
    "stash_context_offload_compare", COMPARE_PATH
)
COMPARE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(COMPARE)


def file_sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class CompareInputBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="stash-compare-boundary-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.private_root = self.root / "private"
        self.private_root.mkdir(mode=0o700)
        self.outside = self.root / "outside.json"
        self.outside.write_text('{"private":"fixture"}')
        self.outside_evidence = self.root / "outside-evidence"
        self.outside_evidence.mkdir(mode=0o700)
        self.evidence_root = self.root / "reviewer-live"
        self.evidence_root.mkdir(mode=0o700)
        self.evidence = self.evidence_root / "live"
        self.evidence.mkdir(mode=0o700)
        self.stash_parent = self.root / "stash-parent"
        self.plan_root = self.root / "runs"
        self.plan_root.mkdir()
        self.planfile = self.plan_root / "plan.json"
        self.workspace_root = self.root / "workspaces"
        self.workspace_root.mkdir(mode=0o700)
        self.workspace = self.workspace_root / "dsh-retained-review-test"
        self.workspace.mkdir(mode=0o700)
        (self.workspace / "repo").mkdir(mode=0o755)
        self.workspace_outside = self.root / "outside-workspace"
        self.workspace_outside.mkdir(mode=0o700)
        (self.workspace_outside / "repo").mkdir(mode=0o755)
        self.node = self.root / "node"
        self.node.write_text("#!/bin/sh\nprintf '{}\\n'\n")
        self.node.chmod(0o700)
        self.library = self.root / "pruner.mjs"
        self.library.write_text("export const untrusted = true;\n")
        self.stash = self.root / "stash"
        self.stash.write_text(
            "#!/bin/sh\n"
            'case "$1" in\n'
            '  status) printf "state: ready\\n" ;;\n'
            '  usage-analytics) printf "off\\n" ;;\n'
            "  *) : ;;\n"
            "esac\n"
        )
        self.stash.chmod(0o700)

    def main_inputs(
        self,
        *,
        evidence=None,
        planfile=None,
        source=None,
        workspace=None,
        receipt_updates=None,
    ):
        evidence = Path(evidence or self.evidence)
        evidence.mkdir(parents=True, exist_ok=True, mode=0o700)
        planfile = Path(planfile or self.planfile)
        planfile.parent.mkdir(parents=True, exist_ok=True)
        plan = {"source": source or {}, "targets": []}
        plan_bytes = json.dumps(plan, sort_keys=True).encode()
        planfile.write_bytes(plan_bytes)
        request = json.dumps(
            {"messages": [{"role": "user", "content": "fixture"}]}
        ).encode()
        turns_root = evidence / "turns"
        turns_root.mkdir(parents=True, exist_ok=True, mode=0o700)
        turns = turns_root / "turn-1"
        turns.mkdir(mode=0o700, exist_ok=True)
        (turns / "provider-request.json").write_bytes(request)
        receipt = {
            "status": "COMPLETED",
            "plan_sha256": hashlib.sha256(plan_bytes).hexdigest(),
            "turns": [
                {
                    "id": "turn-1",
                    "request_sha256": hashlib.sha256(request).hexdigest(),
                }
            ],
            "review": {"findings": []},
        }
        receipt.update(receipt_updates or {})
        (evidence / "experiment-receipt.json").write_text(json.dumps(receipt))
        (evidence / "workspace.json").write_text(
            json.dumps({"path": str(workspace or self.workspace)})
        )
        return plan

    def patch_roots(self):
        return (
            patch.object(COMPARE, "EVIDENCE_ROOT", self.evidence_root, create=True),
            patch.object(COMPARE, "PLAN_ROOT", self.plan_root, create=True),
            patch.object(COMPARE, "WORKSPACE_ROOT", self.workspace_root, create=True),
            patch.object(
                COMPARE, "STASH_REPLAY_PARENT", self.stash_parent, create=True
            ),
        )

    def patch_pinned_tools(self):
        return (
            patch.object(
                COMPARE, "NODE_BINARY_SHA256", file_sha256(self.node), create=True
            ),
            patch.object(
                COMPARE,
                "DSH_PRUNER_LIBRARY_SHA256",
                file_sha256(self.library),
                create=True,
            ),
            patch.object(
                COMPARE, "STASH_BINARY_SHA256", file_sha256(self.stash), create=True
            ),
        )

    def run_main(self, evidence=None, planfile=None):
        roots = self.patch_roots()
        pins = self.patch_pinned_tools()
        with contextlib.ExitStack() as stack:
            for item in (*roots, *pins):
                stack.enter_context(item)
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                COMPARE.main(
                    str(evidence or self.evidence),
                    str(planfile or self.planfile),
                    str(self.node),
                    str(self.library),
                    str(self.stash),
                )
            return json.loads(output.getvalue())

    def test_fixture_reads_an_immutable_result_inside_the_private_replay_root(self):
        fixture = self.private_root / "records.json"
        fixture.write_text(json.dumps({"call-1": "captured result"}))
        request = json.dumps(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {"name": "result", "arguments": {"id": "call-1"}},
            }
        )
        output = io.StringIO()
        with (
            patch.object(COMPARE, "STASH_REPLAY_ROOT", self.private_root, create=True),
            patch("sys.stdin", io.StringIO(request + "\n")),
            contextlib.redirect_stdout(output),
        ):
            COMPARE.fixture(str(fixture))
        reply = json.loads(output.getvalue())
        self.assertEqual(reply["result"]["content"][0]["text"], "captured result")

    def test_fixture_rejects_a_path_outside_the_private_replay_root(self):
        with (
            patch.object(COMPARE, "STASH_REPLAY_ROOT", self.private_root, create=True),
            patch("sys.stdin", io.StringIO("")),
            self.assertRaisesRegex(ValueError, "fixture_path_outside_allowed_root"),
        ):
            COMPARE.fixture(str(self.outside))

    def test_fixture_rejects_a_symlink_escape_from_the_private_replay_root(self):
        link = self.private_root / "records.json"
        link.symlink_to(self.outside)
        with (
            patch.object(COMPARE, "STASH_REPLAY_ROOT", self.private_root, create=True),
            patch("sys.stdin", io.StringIO("")),
            self.assertRaisesRegex(ValueError, "fixture_path_symlink"),
        ):
            COMPARE.fixture(str(link))

    def test_main_rejects_evidence_outside_the_private_runtime_root_before_reading(
        self,
    ):
        self.main_inputs(evidence=self.outside_evidence)
        with self.assertRaisesRegex(ValueError, "evidence_path_outside_allowed_root"):
            self.run_main(self.outside_evidence, self.planfile)

    def test_main_rejects_a_plan_outside_the_repository_run_root_before_reading(self):
        outside_plan = self.root / "outside-plan.json"
        self.main_inputs(planfile=outside_plan)
        with self.assertRaisesRegex(ValueError, "plan_path_outside_allowed_root"):
            self.run_main(self.evidence, outside_plan)

    def test_main_rejects_a_workspace_outside_the_private_runtime_root(self):
        self.main_inputs(workspace=self.workspace_outside)
        with self.assertRaisesRegex(ValueError, "workspace_path_outside_allowed_root"):
            self.run_main()

    def test_main_accepts_matching_evidence_and_pinned_local_tools(self):
        self.main_inputs()
        result = self.run_main(planfile="plan.json")
        self.assertEqual(result["turns"], 1)
        self.assertEqual(result["unique_tool_results"], 0)
        self.assertEqual(result["C_full_results_verified"], 0)
        self.assertEqual(result["A"]["final_message_bytes"], 35)

    def test_main_rejects_a_plan_that_does_not_match_the_receipt(self):
        self.main_inputs(receipt_updates={"plan_sha256": "0" * 64})
        with self.assertRaisesRegex(ValueError, "plan_sha256_mismatch"):
            self.run_main()

    def test_main_rejects_a_turn_id_that_escapes_the_evidence_directory(self):
        self.main_inputs()
        receipt_path = self.evidence / "experiment-receipt.json"
        receipt = json.loads(receipt_path.read_text())
        receipt["turns"][0]["id"] = "../outside"
        receipt_path.write_text(json.dumps(receipt))
        with self.assertRaisesRegex(ValueError, "turn_id_invalid"):
            self.run_main()

    def test_main_rejects_source_path_traversal_out_of_the_snapshot(self):
        escaped = self.workspace / "outside.py"
        escaped.write_text("synthetic source")
        source_hash = file_sha256(escaped)
        self.main_inputs(source={"../outside.py": {"sha256": source_hash}})
        with self.assertRaisesRegex(ValueError, "source_path_outside_workspace"):
            self.run_main()

    def test_native_pruner_rejects_an_unpinned_executable_before_execution(self):
        marker = self.root / "node-was-executed"
        executable = self.root / "untrusted-node"
        executable.write_text(f"#!/bin/sh\ntouch '{marker}'\nprintf '{{}}\\n'")
        executable.chmod(0o700)
        with (
            patch.object(COMPARE, "NODE_BINARY_SHA256", "0" * 64, create=True),
            self.assertRaisesRegex(ValueError, "node_binary_sha256_mismatch"),
        ):
            COMPARE.native_pruner({}, str(executable), str(self.library))
        self.assertFalse(
            marker.exists(), "unverified executable ran before its identity was checked"
        )

    def test_native_pruner_rejects_an_unpinned_library_before_execution(self):
        marker = self.root / "node-was-executed"
        executable = self.root / "node"
        executable.write_text(f"#!/bin/sh\ntouch '{marker}'\nprintf '{{}}\\n'")
        executable.chmod(0o700)
        node_hash = file_sha256(executable)
        with (
            patch.object(COMPARE, "NODE_BINARY_SHA256", node_hash, create=True),
            patch.object(COMPARE, "DSH_PRUNER_LIBRARY_SHA256", "0" * 64, create=True),
            self.assertRaisesRegex(ValueError, "dsh_library_sha256_mismatch"),
        ):
            COMPARE.native_pruner({}, str(executable), str(self.library))
        self.assertFalse(
            marker.exists(), "node ran before the DSH library identity was checked"
        )

    def test_stash_replay_uses_a_private_parent_and_removes_temporary_state(self):
        with (
            patch.object(
                COMPARE, "STASH_BINARY_SHA256", file_sha256(self.stash), create=True
            ),
            patch.object(
                COMPARE, "STASH_REPLAY_PARENT", self.stash_parent, create=True
            ),
        ):
            previews, stored, _ = COMPARE.stash_previews({}, self.stash)
        self.assertEqual(previews, {})
        self.assertEqual(stored, {})
        self.assertEqual(self.stash_parent.stat().st_mode & 0o777, 0o700)
        self.assertEqual(list(self.stash_parent.iterdir()), [])

    def test_stash_replay_rejects_an_unpinned_binary_before_execution(self):
        marker = self.root / "stash-was-executed"
        executable = self.root / "untrusted-stash"
        executable.write_text(
            "#!/bin/sh\n"
            f"touch '{marker}'\n"
            'if [ "$1" = "usage-analytics" ]; then printf "off\\n"; fi\n'
            'if [ "$1" = "status" ]; then printf "state: ready\\n"; fi\n'
        )
        executable.chmod(0o700)
        with (
            patch.object(COMPARE, "STASH_BINARY_SHA256", "0" * 64, create=True),
            self.assertRaisesRegex(ValueError, "stash_binary_sha256_mismatch"),
        ):
            COMPARE.stash_previews({}, executable)
        self.assertFalse(
            marker.exists(),
            "unverified Stash executable ran before its identity was checked",
        )


if __name__ == "__main__":
    unittest.main()
