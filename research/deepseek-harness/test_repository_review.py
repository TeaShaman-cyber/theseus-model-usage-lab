"""Review evidence and coverage are distinct from a native final message."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from repository_review import assess, review_profile

SOURCES = {"module.py": "def f():\n    return 0\n", "test_module.py": "assert f() == 1\n"}


def finding(line=2, quote="    return 0"):
    return {"path": "module.py", "line": line, "quote": quote,
            "trigger": "call f", "expected": "1", "observed": "0"}


def answer(findings=(), unresolved=()):
    return json.dumps({"findings": list(findings), "unresolved": list(unresolved)})


class RepositoryReviewTests(unittest.TestCase):
    def test_early_final_is_partial_not_clean(self):
        r = assess(answer(), SOURCES, {"module.py"}, {})
        self.assertEqual(r["coverage"], "PARTIAL")
        self.assertEqual(r["unread_target_lines"], {"module.py": [1, 2]})

    def test_partial_read_does_not_certify_whole_target(self):
        r = assess(answer([finding()]), SOURCES, {"module.py"}, {"module.py": {2}})
        self.assertEqual(r["coverage"], "PARTIAL")
        self.assertEqual(len(r["findings"]), 1)

    def test_complete_source_read_is_not_clean_certificate(self):
        r = assess(answer(), SOURCES, {"module.py"}, {"module.py": {1, 2}})
        self.assertEqual(r["coverage"], "TARGET_READ")
        self.assertNotIn("verdict", r)

    def test_no_arbitrary_finding_count_quota(self):
        rows = [dict(finding(), trigger=f"scenario {i}") for i in range(7)]
        r = assess(answer(rows), SOURCES, {"module.py"}, {"module.py": {1, 2}})
        self.assertEqual(r["findings"], rows)

    def test_unknown_evidence_remains_visible(self):
        r = assess(answer([finding()], ["API contract unknown"]), SOURCES,
                   {"module.py"}, {"module.py": {1, 2}})
        self.assertEqual(r["coverage"], "PARTIAL")
        self.assertEqual(r["unresolved"], ["API contract unknown"])

    def test_false_anchor_rejected(self):
        for row in (finding(2, "wrong"), dict(finding(), path="../module.py")):
            with self.assertRaises(ValueError):
                assess(answer([row]), SOURCES, {"module.py"}, {})

    def test_read_only_profile(self):
        profile = review_profile(12345, output_cap=65536)
        self.assertIn("baseURL: http://127.0.0.1:12345/v1", profile)
        self.assertNotIn("- id: tool-fs-search\n  disabled: true", profile)
        self.assertIn("write: false", profile)
        self.assertIn("- id: tool-bash\n  disabled: true", profile)
        self.assertIn("reasoning: low", profile)

    def test_delivery_records_only_returned_original_lines(self):
        from repository_review import read_lines
        result = "<path>/fixture/module.py</path>\n<type>file</type>\n<content>\n2:     return 0\n</content>"
        self.assertEqual(read_lines(result, SOURCES["module.py"]), {2})
        self.assertEqual(read_lines(result.replace("return 0", "return 9"), SOURCES["module.py"]), set())
        self.assertEqual(read_lines("read denied", SOURCES["module.py"]), set())

    def test_tool_text_projection_supported(self):
        from repository_review import read_lines
        text = "<content>\n1: def f():\n2:     return 0\n</content>"
        self.assertEqual(read_lines([{"type":"text","text":text}], SOURCES["module.py"]), {1,2})

    def test_profile_uses_provider_context_and_explicit_budget(self):
        profile = review_profile(12345, output_cap=262144)
        self.assertIn("contextWindow: 1048576", profile)
        self.assertIn("maxTokens: 262144", profile)

    def test_resume_targets_observed_gap_not_a_call_quota(self):
        from repository_review import continuation
        r = assess(answer(), SOURCES, {"module.py"}, {"module.py": {1}})
        message = continuation(r)
        self.assertIn("module.py", message)
        self.assertIn("2", message)
        r = assess(answer(), SOURCES, {"module.py"}, {"module.py": {1, 2}})
        self.assertIsNone(continuation(r))

    def test_observed_reads_uses_actual_correlated_tool_history(self):
        from repository_review import observed_reads
        call = {"role":"assistant","tool_calls":[{"id":"r","function":{
            "name":"read","arguments":json.dumps({"file_path":"./module.py"})}}]}
        result = {"role":"tool","tool_call_id":"r","content":
            "<content>\n2:     return 0\n</content>"}
        self.assertEqual(observed_reads([call,result],SOURCES), {"module.py":{2}})
        self.assertEqual(observed_reads([result,call],SOURCES), {})
        self.assertEqual(observed_reads([call,dict(result,tool_call_id="other")],SOURCES), {})
        self.assertEqual(observed_reads([call,dict(result,content="permission denied")],SOURCES), {})

    def test_untrusted_path_does_not_contribute_evidence(self):
        from repository_review import observed_reads
        result = {"role":"tool","tool_call_id":"r","content":
            "<content>\n2:     return 0\n</content>"}
        for path in ("../module.py","/another/module.py","not-in-source.py"):
            call = {"role":"assistant","tool_calls":[{"id":"r","function":{
                "name":"read","arguments":json.dumps({"file_path":path})}}]}
            self.assertEqual(observed_reads([call,result],SOURCES,root="/fixture"),{})
        call = {"role":"assistant","tool_calls":[{"id":"r","function":{
            "name":"read","arguments":json.dumps({"file_path":"/fixture/module.py"})}}]}
        self.assertEqual(observed_reads([call,result],SOURCES,root="/fixture"),{"module.py":{2}})


class SourceSnapshotTests(unittest.TestCase):
    def manifest(self, files):
        import hashlib
        return {name: {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
                for name, data in files.items()}

    def test_manifest_reader_rejects_extra_binary_cache_before_utf8_decode(self):
        import repository_review
        reader = getattr(repository_review, "read_manifest_sources", None)
        self.assertTrue(callable(reader), "read_manifest_sources must verify the frozen file manifest")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            (root / "pkg").mkdir(parents=True)
            source = b"def f():\n    return 1\n"
            (root / "pkg" / "module.py").write_bytes(source)
            cache = root / "pkg" / "__pycache__"
            cache.mkdir()
            (cache / "module.cpython-312.pyc").write_bytes(b"\xff\x00not utf-8")
            with self.assertRaises(ValueError) as caught:
                reader(root, self.manifest({"pkg/module.py": source}))
            self.assertEqual(caught.exception.extra_files,
                             ("pkg/__pycache__/module.cpython-312.pyc",))

    def test_manifest_reader_checks_exact_bytes_and_sha256(self):
        import repository_review
        reader = getattr(repository_review, "read_manifest_sources", None)
        self.assertTrue(callable(reader), "read_manifest_sources must be available")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            source = b"alpha\r\nbeta\n"
            (root / "module.py").write_bytes(source)
            manifest = self.manifest({"module.py": source})
            self.assertEqual(reader(root, manifest), {"module.py": source.decode("utf-8")})
            (root / "module.py").write_bytes(b"changed")
            with self.assertRaises(ValueError) as caught:
                reader(root, manifest)
            self.assertEqual(caught.exception.changed_files, ("module.py",))

    def test_manifest_reader_rejects_traversal_and_symlinks(self):
        import repository_review
        reader = getattr(repository_review, "read_manifest_sources", None)
        self.assertTrue(callable(reader), "read_manifest_sources must be available")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            source = b"safe\n"
            import hashlib
            entry = {"bytes": len(source), "sha256": hashlib.sha256(source).hexdigest()}
            with self.assertRaises(ValueError) as caught:
                reader(root, {"../escape.py": entry})
            self.assertEqual(caught.exception.unsafe_paths, ("../escape.py",))
            with self.assertRaises(ValueError) as caught:
                reader(root, {"bad\x00path": entry})
            self.assertEqual(caught.exception.unsafe_paths, ("bad\x00path",))
            outside = Path(tmp) / "outside.py"
            outside.write_bytes(source)
            (root / "module.py").symlink_to(outside)
            with self.assertRaises(ValueError) as caught:
                reader(root, {"module.py": entry})
            self.assertEqual(caught.exception.unsafe_paths, ("module.py",))

    def test_manifest_reader_does_not_follow_symlink_directories(self):
        import hashlib
        import repository_review
        reader = getattr(repository_review, "read_manifest_sources", None)
        self.assertTrue(callable(reader), "read_manifest_sources must be available")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            outside = Path(tmp) / "outside"
            outside.mkdir()
            source = b"secret = True\n"
            (outside / "module.py").write_bytes(source)
            (root / "linked").symlink_to(outside, target_is_directory=True)
            entry = {"bytes": len(source), "sha256": hashlib.sha256(source).hexdigest()}
            with self.assertRaises(ValueError) as caught:
                reader(root, {"linked/module.py": entry})
            self.assertEqual(caught.exception.unsafe_paths, ("linked",))
            self.assertEqual(caught.exception.missing_files, ("linked/module.py",))

    def test_qa_copy_excludes_unmanifested_binary_cache(self):
        import repository_review
        copy_for_qa = getattr(repository_review, "copy_snapshot_for_qa", None)
        self.assertTrue(callable(copy_for_qa), "copy_snapshot_for_qa must be available")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            package = root / "pkg"
            package.mkdir(parents=True)
            source = b"value = 1\n"
            (package / "module.py").write_bytes(source)
            cache = package / "__pycache__"
            cache.mkdir()
            (cache / "module.pyc").write_bytes(b"\xffbinary")
            qa = Path(tmp) / "qa-repo"
            copy_for_qa(root, self.manifest({"pkg/module.py": source}), qa)
            self.assertEqual((qa / "pkg/module.py").read_bytes(), source)
            self.assertFalse((qa / "pkg" / "__pycache__").exists())
            self.assertFalse((root / "pkg" / "module.py").is_symlink())

    def test_snapshot_status_returns_typed_diagnostic_instead_of_raising(self):
        import repository_review
        status = getattr(repository_review, "snapshot_status", None)
        self.assertTrue(callable(status), "snapshot_status must be available")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            source = b"safe\n"
            (root / "module.py").write_bytes(source)
            (root / "__pycache__").mkdir()
            (root / "__pycache__" / "module.pyc").write_bytes(b"\xffbinary")
            result = status(root, self.manifest({"module.py": source}), {"module.py": source.decode()})
            self.assertFalse(result["verified"])
            self.assertEqual(result["reason"], "snapshot_integrity")
            self.assertEqual(result["details"]["extra_files"], ["__pycache__/module.pyc"])

    def test_snapshot_status_accepts_exact_unchanged_manifest(self):
        import repository_review
        status = getattr(repository_review, "snapshot_status", None)
        self.assertTrue(callable(status), "snapshot_status must be available")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            source = b"safe\n"
            (root / "module.py").write_bytes(source)
            result = status(root, self.manifest({"module.py": source}), {"module.py": source.decode()})
            self.assertTrue(result["verified"])
            self.assertEqual(result["file_count"], 1)
            self.assertEqual(result["mismatch_files"], [])

    def test_sealed_python_package_imports_without_writing_bytecode(self):
        import os
        import subprocess
        import sys
        import repository_review
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            package = root / "session_search"
            package.mkdir(parents=True)
            init = b""
            module = b"VALUE = 42\n"
            (package / "__init__.py").write_bytes(init)
            (package / "probe.py").write_bytes(module)
            manifest = self.manifest({
                "session_search/__init__.py": init,
                "session_search/probe.py": module,
            })
            repository_review.seal_snapshot(root, manifest)
            env = {k:v for k,v in os.environ.items()
                   if k not in {"PYTHONDONTWRITEBYTECODE", "PYTHONPYCACHEPREFIX"}}
            env["PYTHONPATH"] = str(root)
            subprocess.run(
                [sys.executable, "-c", "from session_search.probe import VALUE; assert VALUE == 42"],
                env=env, check=True, capture_output=True, text=True, timeout=10)
            self.assertFalse(any(root.rglob("__pycache__")))
            self.assertEqual(repository_review.read_manifest_sources(root, manifest),
                             {"session_search/__init__.py": "", "session_search/probe.py": "VALUE = 42\n"})

    def test_seal_snapshot_prevents_model_visible_cache_writes(self):
        import stat
        import repository_review
        seal = getattr(repository_review, "seal_snapshot", None)
        self.assertTrue(callable(seal), "seal_snapshot must make the model view immutable")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            package = root / "pkg"
            package.mkdir(parents=True)
            source = b"value = 1\n"
            (package / "module.py").write_bytes(source)
            seal(root, self.manifest({"pkg/module.py": source}))
            self.assertEqual(stat.S_IMODE(root.stat().st_mode), 0o555)
            self.assertEqual(stat.S_IMODE(package.stat().st_mode), 0o555)
            self.assertEqual(stat.S_IMODE((package / "module.py").stat().st_mode), 0o444)
            with self.assertRaises(PermissionError):
                (package / "__pycache__").mkdir()

    def test_qa_copy_rejects_symlink_source_root(self):
        import repository_review
        copy_for_qa = getattr(repository_review, "copy_snapshot_for_qa", None)
        self.assertTrue(callable(copy_for_qa), "copy_snapshot_for_qa must be available")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "real-repo"
            root.mkdir()
            source = b"value = 1\n"
            (root / "module.py").write_bytes(source)
            alias = Path(tmp) / "repo-link"
            alias.symlink_to(root, target_is_directory=True)
            with self.assertRaises(ValueError):
                copy_for_qa(alias, self.manifest({"module.py": source}), Path(tmp) / "qa")

    def test_qa_copy_is_disjoint_and_remains_writable(self):
        import repository_review
        seal = getattr(repository_review, "seal_snapshot", None)
        copy_for_qa = getattr(repository_review, "copy_snapshot_for_qa", None)
        self.assertTrue(callable(seal) and callable(copy_for_qa),
                        "QA must receive a separate copy of the verified source snapshot")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            package = root / "pkg"
            package.mkdir(parents=True)
            source = b"value = 1\n"
            (package / "module.py").write_bytes(source)
            manifest = self.manifest({"pkg/module.py": source})
            seal(root, manifest)
            qa = Path(tmp) / "qa-repo"
            copy_for_qa(root, manifest, qa)
            self.assertEqual((qa / "pkg/module.py").read_bytes(), source)
            (qa / "pkg" / "__pycache__").mkdir()
            (qa / "pkg" / "__pycache__" / "module.pyc").write_bytes(b"qa-cache")
            self.assertFalse((root / "pkg" / "__pycache__").exists())
            self.assertEqual((root / "pkg" / "module.py").read_bytes(), source)


class RevisionTaskTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo = Path(self.temp.name)
        self.git("init", "-q")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("config", "user.name", "Fixture")
        (self.repo / "module.py").write_text("def add(a, b):\n    return a + b\n")
        self.git("add", "module.py")
        self.git("commit", "-qm", "base")
        self.base = self.git("rev-parse", "HEAD").strip()
        (self.repo / "module.py").write_text("def add(a, b):\n    return a - b\n")
        self.git("commit", "-qam", "head")
        self.head = self.git("rev-parse", "HEAD").strip()

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args], text=True)

    def test_exact_revision_diff_ignores_worktree_edits(self):
        from repository_review import revision_task
        (self.repo / "module.py").write_text("uncommitted sentinel")
        prompt = revision_task(self.repo, self.base, self.head, max_diff_bytes=4096)
        self.assertIn(self.base, prompt)
        self.assertIn(self.head, prompt)
        self.assertIn("-    return a + b", prompt)
        self.assertIn("+    return a - b", prompt)
        self.assertNotIn("uncommitted sentinel", prompt)
        self.assertIn("repository-relative", prompt)

    def test_rejects_moving_refs_and_oversize_diff(self):
        from repository_review import revision_task
        with self.assertRaises(ValueError):
            revision_task(self.repo, self.base, "HEAD", max_diff_bytes=4096)
        with self.assertRaises(ValueError):
            revision_task(self.repo, self.base, self.head, max_diff_bytes=1)

    def test_empty_diff_is_not_a_review_assignment(self):
        from repository_review import revision_task
        with self.assertRaises(ValueError):
            revision_task(self.repo, self.base, self.base, max_diff_bytes=4096)
