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
        allowed = {"reviewer-qa.yml": 39, "tools/dev/specd-check": 14}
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
                ("read", {"file_path": "reviewer-qa.yml", "extra": 1}, "argument_shape")):
            event = {"choices": [{"index": 0, "delta": {"tool_calls": [
                {"index": 0, "function": {"name": name, "arguments": json.dumps(args)}}]}}]}
            with self.assertRaises(ToolPolicyError) as caught:
                check_tool_calls([event], {"reviewer-qa.yml": 39})
            self.assertEqual(caught.exception.code, expected)
            self.assertNotIn("private-path", str(caught.exception))

    def test_native_full_read_window_and_tool_catalog(self):
        from live import check_tool_calls, ToolPolicyError
        import json
        paths = {"reviewer-qa.yml": 39}
        def event(**kwargs):
            return {"choices": [{"index": 0, "delta": {"tool_calls": [
                {"index": 0, "function": {"name": "read", "arguments":
                    json.dumps({"file_path": "reviewer-qa.yml", **kwargs})}}]}}]}
        check_tool_calls([event(offset=1, limit=100)], paths)
        check_tool_calls([event(limit=39)], paths)
        for args in ({"offset": 2}, {"offset": True}, {"limit": 38},
                     {"limit": 2001}, {"limit": 39.5}, {"limit": False}):
            with self.assertRaises(ToolPolicyError):
                check_tool_calls([event(**args)], paths)
        body = self.body()
        body["tools"].append({"function": {"name": "grep"}})
        with self.assertRaises(ValueError):
            Budget(allowed_paths=paths).admit(body)

    def test_explicit_thinking_budget(self):
        for mode in ("off", "low"):
            body = dict(self.body(), tools=[], thinking={"type": "disabled" if mode == "off" else "enabled"})
            if mode == "low":
                body["reasoning_effort"] = "low"
            Budget(plain=True, allowed_paths={}, reasoning=mode).admit(body)
            for change in ({"thinking": None}, {"reasoning_effort": "max"}, {"max_tokens": 2049}):
                budget = Budget(plain=True, allowed_paths={}, reasoning=mode)
                with self.assertRaises(ValueError):
                    budget.admit(dict(body, **change))
                self.assertFalse(budget.requests)

    def test_expanded_cap_is_explicit_and_bounded(self):
        body = dict(self.body(), tools=[], thinking={"type": "enabled"},
                    reasoning_effort="low", max_tokens=8192)
        with self.assertRaises(ValueError):
            Budget(plain=True, reasoning="low").admit(body)
        budget = Budget(plain=True, reasoning="low", output_cap=8192)
        self.assertEqual(budget.admit(body)["max_tokens"], 8192)
        with self.assertRaises(ValueError):
            budget.admit(body)
        for cap in (8193, 2048, True):
            with self.assertRaises(ValueError):
                Budget(plain=True, reasoning="low", output_cap=8192).admit(dict(body, max_tokens=cap))
        with self.assertRaises(ValueError):
            Budget(plain=True, reasoning="off", output_cap=8192)
