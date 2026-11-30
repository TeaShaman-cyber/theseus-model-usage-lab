import unittest

from live import Budget, validate_review


class LiveContractTests(unittest.TestCase):
    def body(self):
        return {"model": "deepseek-v4.1-flash-1017", "stream": True,
                "max_tokens": 2048, "messages": [{"role": "user", "content": "fixture"}],
                "tools": [{"function": {"name": "read"}}]}

    def test_budget_counts_attempts_before_transport(self):
        budget = Budget()
        for _ in range(4):
            budget.admit(self.body())
        with self.assertRaises(ValueError):
            budget.admit(self.body())
        self.assertEqual(len(budget.requests), 4)

    def test_reject_wrong_model_unbounded_or_mutating_tools(self):
        for change in ({"model": "other"}, {"max_tokens": 2049},
                       {"max_tokens": True}, {"stream": False},
                       {"tools": [{"function": {"name": "bash"}}]}):
            budget = Budget()
            with self.assertRaises(ValueError):
                budget.admit(dict(self.body(), **change))
            self.assertFalse(budget.requests)

    def test_require_real_read_and_independently_check_witness(self):
        events = [
            {"type": "session", "sessionId": "s"},
            {"type": "tool_call", "callId": "c", "tool": "read", "input": {"file_path": "calc.py"}},
            {"type": "tool_result", "callId": "c", "status": "completed", "result": "return a - b"},
            {"type": "final", "sessionId": "s", "reason": {"kind": "completed"},
             "text": '{"verdict":"BUG","path":"calc.py","line":2,"trigger":[2,3],"expected":5,"observed":-1}'},
        ]
        self.assertEqual(validate_review(events, 0)["verdict"], "BUG")
        with self.assertRaises(ValueError):
            validate_review([events[0], events[-1]], 0)
        with self.assertRaises(ValueError):
            validate_review(events, 1)
        events[-1]["text"] = events[-1]["text"].replace("-1", "5")
        with self.assertRaises(ValueError):
            validate_review(events, 0)

    def test_fragmented_tool_arguments_are_checked_before_forwarding(self):
        from live import check_tool_calls
        import json
        def chunk(name=None, args="", ident=None):
            f = {"arguments": args}
            if name:
                f["name"] = name
            t = {"index": 0, "function": f}
            if ident:
                t["id"] = ident
            return {"choices": [{"index": 0, "delta": {"tool_calls": [t]}}]}
        allowed = {"reviewer-qa.yml", "tools/dev/specd-check"}
        valid = [chunk("read", '{"file_', "c"), chunk(args='path":"reviewer-qa.yml"}')]
        check_tool_calls(valid, allowed)
        for tool, path in (("read", "/etc/passwd"), ("read", "../reviewer-qa.yml"),
                           ("grep", "reviewer-qa.yml")):
            with self.assertRaises(ValueError):
                check_tool_calls([chunk(tool, json.dumps({"file_path": path}), "c")], allowed)
        with self.assertRaises(ValueError):
            check_tool_calls([chunk("read", '{"file_path":"reviewer-qa.yml","file_path":"/etc/passwd"}', "c")], allowed)

    def test_tool_rejection_has_safe_reason_not_arguments(self):
        from live import check_tool_calls, ToolPolicyError
        import json
        for name, args, expected in (
                ("grep", {"file_path": "private-path"}, "tool_name"),
                ("read", {"file_path": "private-path"}, "path"),
                ("read", {"file_path": "reviewer-qa.yml", "offset": 1}, "argument_shape")):
            event = {"choices": [{"index": 0, "delta": {"tool_calls": [
                {"index": 0, "function": {"name": name, "arguments": json.dumps(args)}}]}}]}
            with self.assertRaises(ToolPolicyError) as caught:
                check_tool_calls([event], {"reviewer-qa.yml"})
            self.assertEqual(caught.exception.code, expected)
            self.assertNotIn("private-path", str(caught.exception))
