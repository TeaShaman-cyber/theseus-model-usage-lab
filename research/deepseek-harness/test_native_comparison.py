import json
import unittest
from native_comparison import ComparisonBudget, provider_body, validate_proposals, adjudicate, FIXTURE, expected_line

def request(tool="read"):
    return {"model":"deepseek-v4.1-flash-1017","stream":True,"max_tokens":2048,
            "thinking":{"type":"enabled"},"reasoning_effort":"low",
            "messages":[{"role":"user","content":"fixture"}],"tools":[{"function":{"name":tool}}]}

def event(name,args):
    return {"choices":[{"index":0,"delta":{"tool_calls":[{"index":0,"id":"c",
                "function":{"name":name,"arguments":json.dumps(args)}}]}}]}

class ComparisonTests(unittest.TestCase):
    def test_budget_and_provider_wire(self):
        b=ComparisonBudget("file",None)
        for _ in range(4):b.admit(request())
        with self.assertRaises(ValueError):b.admit(request())
        transformed=json.loads(provider_body(json.dumps(request()).encode()))
        self.assertEqual(transformed["model"],"deepseek-ai/DeepSeek-V4.1-Flash-1017")
        self.assertEqual(transformed["stream_options"],{"include_usage":True})
        self.assertNotIn("thinking",transformed)

    def test_policy_nullable_and_negative(self):
        validate_proposals([{"choices":[{"delta":{"tool_calls":None,"function_call":None}}]},
                            event("read",{"file_path":"receipt.py"})],"file")
        validate_proposals([event("mcp__evidence__search",{"term":"seconds"})],"sql")
        for arm,name,args in (("file","read",{"file_path":"/etc/passwd"}),
                              ("sql","mcp__evidence__read",{"start":1,"end":99}),
                              ("sql","bash",{}),("file","read",{"file_path":"receipt.py","offset":0})):
            with self.assertRaises(ValueError):validate_proposals([event(name,args)],arm)

    def test_witness_and_evidence(self):
        line=expected_line()
        self.assertTrue(adjudicate({"verdict":"BUG","line":line,"quote":FIXTURE.splitlines()[line-1].strip(),"trigger":True}, {line}))
        self.assertFalse(adjudicate({"verdict":"BUG","line":line,"quote":FIXTURE.splitlines()[line-1].strip(),"trigger":True}, set()))
        self.assertFalse(adjudicate({"verdict":"BUG","line":line,"quote":FIXTURE.splitlines()[line-1].strip(),"trigger":1}, {line}))

    def test_native_read_can_select_window_inside_same_fixture(self):
        from native_comparison import validate_file
        from live import ToolPolicyError
        validate_file({"file_path":"receipt.py","offset":13,"limit":2})
        for args,code in (({"file_path":"../receipt.py"},"path"),
                          ({"file_path":"receipt.py","offset":True},"read_window"),
                          ({"file_path":"receipt.py","limit":2001},"read_window"),
                          ({"file_path":"receipt.py","offset":999},"read_window"),
                          ({"file_path":"receipt.py","extra":1},"argument_shape")):
            with self.assertRaises(ToolPolicyError) as caught:
                validate_file(args)
            self.assertEqual(caught.exception.code,code)

    def test_exact_fixture_aliases_only(self):
        from native_comparison import validate_file
        from pathlib import Path
        root=Path("/tmp/fixture/repo")
        for path in ("receipt.py","./receipt.py",str(root/"receipt.py")):
            validate_file({"file_path":path},root)
        for path in ("../receipt.py","/tmp/other/receipt.py","receipt.py/../receipt.py"):
            with self.assertRaises(ValueError):
                validate_file({"file_path":path},root)

    def test_parallel_readonly_calls_bounded_and_distinct(self):
        calls=[event("mcp__evidence__catalog",{})["choices"][0]["delta"]["tool_calls"][0],
               event("mcp__evidence__search",{"term":"seconds"})["choices"][0]["delta"]["tool_calls"][0]]
        calls[1].update(index=1,id="d")
        def batch(rows):
            return [{"choices":[{"index":0,"delta":{"tool_calls":rows}}]}]
        validate_proposals(batch(calls),"sql")
        with self.assertRaises(ValueError):
            validate_proposals(batch(calls+[dict(calls[0],index=2,id="e")]),"sql")
        with self.assertRaises(ValueError):
            validate_proposals(batch([calls[0],dict(calls[1],id="c")]),"sql")

    def test_sql_rejection_has_specific_safe_code(self):
        from live import ToolPolicyError
        for name,args,code in (
            ("read",{"start":1,"end":25},"sql_range_budget"),
            ("read",{"start":5,"end":2},"sql_range"),
            ("read",{"start":True,"end":2},"sql_range"),
            ("read",{"start":1,"end":2,"path":"PRIVATE"},"sql_argument_shape"),
            ("search",{"term":""},"sql_search_term"),
            ("catalog",{"extra":"PRIVATE"},"sql_argument_shape"),
        ):
            with self.subTest(name=name,args=args), self.assertRaises(ToolPolicyError) as caught:
                validate_proposals([event("mcp__evidence__"+name,args)],"sql")
            self.assertEqual(caught.exception.code,code)
            self.assertNotIn("PRIVATE",str(caught.exception))

    def test_invalid_json_has_safe_code(self):
        from live import ToolPolicyError
        malformed=event("mcp__evidence__read",{})
        malformed["choices"][0]["delta"]["tool_calls"][0]["function"]["arguments"]="{PRIVATE"
        with self.assertRaises(ToolPolicyError) as caught:
            validate_proposals([malformed],"sql")
        self.assertEqual(caught.exception.code,"argument_json")
