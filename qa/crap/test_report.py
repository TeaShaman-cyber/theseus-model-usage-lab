import unittest
from crapper.coverage import FileCoverage
from crapper.languages import functions_in_file
from report import describe, tracked_modules


class ReportTests(unittest.TestCase):
    def test_known_branch_and_missing(self):
        unit, = functions_in_file("python", "def choose(x):\n    if x:\n        return 1\n    return 0\n", "cal.py", ".")
        self.assertEqual(unit.complexity, 2)
        self.assertIsNone(describe(unit, None)["crap"])
        record = FileCoverage()
        self.assertIsNone(describe(unit, record)["crap"])
        for covered, score in ((0, 6), (1, 2.5), (2, 2)):
            record.branches[2] = (covered, 2)
            result = describe(unit, record)
            self.assertEqual((result["coverage_kind"], result["covered"], result["total"], result["crap"]),
                             ("branch", covered, 2, score))

    def test_line_fallback_not_branch(self):
        unit, = functions_in_file("python", "def identity(x):\n    return x\n", "cal.py", ".")
        record = FileCoverage()
        record[2] = (1, 1)
        result = describe(unit, record)
        self.assertEqual((result["coverage_kind"], result["crap"]), ("line", 1))

    def test_inventory(self):
        paths = tracked_modules()
        self.assertIn("research/deepseek-harness/live.py", paths)
        self.assertIn("research/deepseek-harness/provider_experiment.py", paths)
        self.assertTrue(all(not p.rsplit("/", 1)[-1].startswith("test_") for p in paths))
