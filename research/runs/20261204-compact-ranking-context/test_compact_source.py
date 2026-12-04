import unittest
from compact_source import excerpt


class ExcerptTest(unittest.TestCase):
    def test_complete_function_preserves_lines_and_marks_gaps(self):
        src = b"DATA = [1]\n\ndef relevant(row):\n    if row['gold']:\n        return row['gold']\n    return []\n\ndef other():\n    return 3\n"
        result = excerpt(src, {"gold"})
        self.assertEqual(result["ranges"], [[3, 6]])
        self.assertEqual(result["omitted"], [[1, 2], [7, 9]])
        self.assertIn("0004 |     if row['gold']:", result["text"])
        self.assertIn("0006 |     return []", result["text"])
        self.assertNotIn("def other", result["text"])

    def test_constructor_and_decorator_retained(self):
        src = b"@decorator\ndef make():\n    return dict(gold=[1])\n"
        self.assertEqual(excerpt(src, {"gold"})["ranges"], [[1, 3]])

    def test_no_match_retains_full_source(self):
        result = excerpt(b"x = 1\n", {"gold"})
        self.assertEqual(result["ranges"], [[1, 1]])
        self.assertEqual(result["omitted"], [])
        self.assertEqual(result["mode"], "full_no_match")
