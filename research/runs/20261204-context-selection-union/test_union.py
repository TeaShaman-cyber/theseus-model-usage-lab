import unittest
from union_study import merge


class UnionTest(unittest.TestCase):
    def test_native_results_are_preserved(self):
        self.assertEqual(merge(["b", "c"], ["a", "b"]), ["a", "b", "c"])

    def test_empty_and_duplicate_channels(self):
        self.assertEqual(merge([], []), [])
        self.assertEqual(merge(["a", "a"], []), ["a"])
