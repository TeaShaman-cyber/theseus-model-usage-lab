import unittest
from historical import parse_review, source_case, project_events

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

    def test_partial_tool_trace_preserves_failure_evidence(self):
        events = [
            {"type": "tool_call", "callId": "c", "tool": "read",
             "input": {"file_path": "tools/dev/specd-check"}},
            {"type": "tool_result", "callId": "c", "status": "completed",
             "result": "check-diff.py"},
            {"type": "tool_call", "callId": "d", "tool": "read",
             "input": {"file_path": "/private/unrelated"}},
            {"type": "tool_result", "callId": "d", "status": "error",
             "result": "private text"},
        ]
        rows = project_events(events)
        self.assertEqual(rows[0], {"tool":"read","file":"specd-check","status":"completed","matched":True})
        self.assertEqual(rows[1], {"tool":"read","file":"OTHER","status":"error","matched":False})

    def test_invalid_review_has_safe_diagnostic(self):
        from historical import ReviewValidationError
        for raw, reason in (
                ("private response", "json"),
                ('{"verdict":"BUG","findings":[]}', "verdict"),
                ('{"verdict":"CLEAN","findings":[],"other":"private"}', "shape")):
            with self.assertRaises(ReviewValidationError) as caught:
                parse_review(raw)
            self.assertEqual(caught.exception.code, reason)
            self.assertNotIn("private", str(caught.exception))
