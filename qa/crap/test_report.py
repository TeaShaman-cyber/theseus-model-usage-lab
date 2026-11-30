import unittest

from report import read_lcov, score


class ReportTests(unittest.TestCase):
    def test_formula_and_unknown(self):
        for hits, expected in [((0, 0), 6), ((1, 0), 2.5), ((1, 1), 2)]:
            with self.subTest(hits=hits):
                cov = {"branch": {(2, "0", str(i)): h for i, h in enumerate(hits)}, "line": {}}
                self.assertEqual(score(2, 1, 4, cov), (sum(hits), 2, "branch", expected))
        self.assertEqual(score(2, 1, 4, None), (0, 0, "unknown", None))
        self.assertEqual(score(2, 1, 4, {"branch": {}, "line": {}}), (0, 0, "unknown", None))

    def test_line_fallback_only_within_function(self):
        cov = {"branch": {(7, "0", "0"): 1}, "line": {2: 1, 3: 0, 8: 1}}
        self.assertEqual(score(2, 1, 4, cov), (1, 2, "line", 2.5))

    def test_exact_paths_and_duplicates(self):
        result = read_lcov("SF:src/a.py\nDA:1,0\nBRDA:2,0,0,-\nBRDA:2,0,1,1\nend_of_record\n")
        self.assertEqual(result["src/a.py"]["branch"], {(2, "0", "0"): 0, (2, "0", "1"): 1})
        for bad in ("SF:/a.py\n", "SF:../a.py\n", "DA:1,0\n", "SF:a.py\nDA:1,0\nDA:1,1\n"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                read_lcov(bad)

    def test_real_complexity_parser(self):
        from crapper.languages import functions_in_file
        source = "def f(x):\n    if x:\n        return 1\n    return 0\n"
        f = functions_in_file("python", source, "fixture.py", ".")[0]
        self.assertEqual(f.complexity, 2)
        self.assertEqual((f.start_line, f.end_line), (1, 4))

    def test_active_research_scope_and_archive_exclusions(self):
        from report import is_measured_source
        for path in ("src/reviewer/packet.py", "research/neurosymbolic/run.py",
                     "research/sandboxes/nous-route-diagnostic/stub_server.py"):
            self.assertTrue(is_measured_source(path))
        for path in ("tests/test_packet.py", "research/jlens-cpu/test_receipt.py",
                     "research/runs/old/replay.py", "qa/crap/report.py", "README.md"):
            self.assertFalse(is_measured_source(path))

    def test_source_read_rejects_traversal_and_symlinks(self):
        import tempfile
        from pathlib import Path
        from report import safe_source

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            (root / "src").mkdir()
            (root / "src/a.py").write_text("def f(): return 1\n")
            self.assertEqual(safe_source(root, "src/a.py"), root / "src/a.py")
            (root / "src/b.py").symlink_to(root / "src/a.py")
            for path in ("src/b.py", "../outside.py", "/etc/passwd", "src/missing.py"):
                with self.subTest(path=path), self.assertRaises(ValueError):
                    safe_source(root, path)
