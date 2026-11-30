import unittest
from historical import parse_review, source_case

class HistoricalTests(unittest.TestCase):
    def test_unknown_not_clean(self):
        for text in ('', '{"findings":[]}', '{"verdict":"UNKNOWN","findings":[]}'):
            with self.assertRaises(ValueError):
                parse_review(text)
    def test_validate_structured_candidate(self):
        self.assertEqual(parse_review('{"verdict":"CLEAN","findings":[]}')['verdict'], 'CLEAN')
        with self.assertRaises(ValueError):
            parse_review('{"verdict":"BUG","findings":[]}')
        with self.assertRaises(ValueError):
            parse_review('{"verdict":"BUG","findings":[{"line":0,"trigger":"x","expected":"x","observed":"x"}]}')
    def test_exact_case_identity(self):
        self.assertIn('workflow_dispatch', source_case('a'))
        with self.assertRaises(ValueError):
            source_case('../a')
