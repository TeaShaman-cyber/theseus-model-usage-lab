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

    def test_terminal_requires_nonempty_session_identity(self):
        import json
        import subprocess
        from historical import collect_agent_result

        for first, last in (({}, {}), ({"sessionId": ""}, {"sessionId": ""}),
                            ({"sessionId": "a"}, {"sessionId": "b"})):
            with self.subTest(first=first, last=last):
                events = [{"type": "session", **first},
                          {"type": "final", "reason": {"kind": "completed"}, "text": "fixture", **last}]
                proc = subprocess.CompletedProcess([], 0, "\n".join(map(json.dumps, events)), "")
                with self.assertRaises(ValueError):
                    collect_agent_result(proc, {})

    def test_terminal_accepts_correlated_identity_only(self):
        import json
        import subprocess
        from historical import collect_agent_result

        events = [{"type": "session", "sessionId": "a"},
                  {"type": "final", "sessionId": "a", "reason": {"kind": "completed"}, "text": "fixture"}]
        proc = subprocess.CompletedProcess([], 0, "\n".join(map(json.dumps, events)), "")
        self.assertEqual(collect_agent_result(proc, {}), ("fixture", []))
        proc.returncode = 1
        with self.assertRaises(ValueError):
            collect_agent_result(proc, {})

    def test_native_fixture_permissions_under_private_umask(self):
        import os
        import subprocess
        from pathlib import Path
        from unittest.mock import patch
        from historical import agent, WORKFLOW_PATH, CHECKER_PATH

        def execute(args, **kwargs):
            if 'headless' not in args:
                return subprocess.CompletedProcess(args, 0, '', '')
            repo = kwargs['cwd']
            profile = Path(args[args.index('--patch')+1])
            for path in (repo, repo/'tools', repo/'tools/dev'):
                self.assertEqual(path.stat().st_mode & 0o777, 0o755)
            for path in (repo/WORKFLOW_PATH, repo/CHECKER_PATH, profile):
                self.assertEqual(path.stat().st_mode & 0o777, 0o644)
            self.assertEqual((repo.parent/'home').stat().st_mode & 0o777, 0o700)
            return subprocess.CompletedProcess(args,0,'{"type":"session","sessionId":"s"}\n{"type":"final","sessionId":"s","reason":{"kind":"completed"},"text":"fixture"}\n','')

        old = os.umask(0o077)
        try:
            with patch('historical.subprocess.run', side_effect=execute):
                self.assertEqual(agent('dsh',1234,'public fixture','public checker',{},packet='fixture'), ('fixture', []))
        finally:
            os.umask(old)
