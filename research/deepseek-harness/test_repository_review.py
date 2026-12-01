"""Review evidence and coverage are distinct from a native final message."""
import json
import unittest

from repository_review import assess, review_profile

SOURCES = {"module.py": "def f():\n    return 0\n", "test_module.py": "assert f() == 1\n"}


def finding(line=2, quote="    return 0"):
    return {"path": "module.py", "line": line, "quote": quote,
            "trigger": "call f", "expected": "1", "observed": "0"}


def answer(findings=(), unresolved=()):
    return json.dumps({"findings": list(findings), "unresolved": list(unresolved)})


class RepositoryReviewTests(unittest.TestCase):
    def test_early_final_is_partial_not_clean(self):
        r = assess(answer(), SOURCES, {"module.py"}, {})
        self.assertEqual(r["coverage"], "PARTIAL")
        self.assertEqual(r["unread_target_lines"], {"module.py": [1, 2]})

    def test_partial_read_does_not_certify_whole_target(self):
        r = assess(answer([finding()]), SOURCES, {"module.py"}, {"module.py": {2}})
        self.assertEqual(r["coverage"], "PARTIAL")
        self.assertEqual(len(r["findings"]), 1)

    def test_complete_source_read_is_not_clean_certificate(self):
        r = assess(answer(), SOURCES, {"module.py"}, {"module.py": {1, 2}})
        self.assertEqual(r["coverage"], "TARGET_READ")
        self.assertNotIn("verdict", r)

    def test_no_arbitrary_finding_count_quota(self):
        rows = [dict(finding(), trigger=f"scenario {i}") for i in range(7)]
        r = assess(answer(rows), SOURCES, {"module.py"}, {"module.py": {1, 2}})
        self.assertEqual(r["findings"], rows)

    def test_unknown_evidence_remains_visible(self):
        r = assess(answer([finding()], ["API contract unknown"]), SOURCES,
                   {"module.py"}, {"module.py": {1, 2}})
        self.assertEqual(r["coverage"], "PARTIAL")
        self.assertEqual(r["unresolved"], ["API contract unknown"])

    def test_false_anchor_rejected(self):
        for row in (finding(2, "wrong"), dict(finding(), path="../module.py")):
            with self.assertRaises(ValueError):
                assess(answer([row]), SOURCES, {"module.py"}, {})

    def test_read_only_profile(self):
        profile = review_profile(12345, output_cap=65536)
        self.assertIn("baseURL: http://127.0.0.1:12345/v1", profile)
        self.assertNotIn("- id: tool-fs-search\n  disabled: true", profile)
        self.assertIn("write: false", profile)
        self.assertIn("- id: tool-bash\n  disabled: true", profile)
        self.assertIn("reasoning: low", profile)

    def test_delivery_records_only_returned_original_lines(self):
        from repository_review import read_lines
        result = "<path>/fixture/module.py</path>\n<type>file</type>\n<content>\n2:     return 0\n</content>"
        self.assertEqual(read_lines(result, SOURCES["module.py"]), {2})
        self.assertEqual(read_lines(result.replace("return 0", "return 9"), SOURCES["module.py"]), set())
        self.assertEqual(read_lines("read denied", SOURCES["module.py"]), set())

    def test_tool_text_projection_supported(self):
        from repository_review import read_lines
        text = "<content>\n1: def f():\n2:     return 0\n</content>"
        self.assertEqual(read_lines([{"type":"text","text":text}], SOURCES["module.py"]), {1,2})

    def test_profile_uses_provider_context_and_explicit_budget(self):
        profile = review_profile(12345, output_cap=262144)
        self.assertIn("contextWindow: 1048576", profile)
        self.assertIn("maxTokens: 262144", profile)

    def test_resume_targets_observed_gap_not_a_call_quota(self):
        from repository_review import continuation
        r = assess(answer(), SOURCES, {"module.py"}, {"module.py": {1}})
        message = continuation(r)
        self.assertIn("module.py", message)
        self.assertIn("2", message)
        r = assess(answer(), SOURCES, {"module.py"}, {"module.py": {1, 2}})
        self.assertIsNone(continuation(r))

    def test_observed_reads_uses_actual_correlated_tool_history(self):
        from repository_review import observed_reads
        call = {"role":"assistant","tool_calls":[{"id":"r","function":{
            "name":"read","arguments":json.dumps({"file_path":"./module.py"})}}]}
        result = {"role":"tool","tool_call_id":"r","content":
            "<content>\n2:     return 0\n</content>"}
        self.assertEqual(observed_reads([call,result],SOURCES), {"module.py":{2}})
        self.assertEqual(observed_reads([result,call],SOURCES), {})
        self.assertEqual(observed_reads([call,dict(result,tool_call_id="other")],SOURCES), {})
        self.assertEqual(observed_reads([call,dict(result,content="permission denied")],SOURCES), {})

    def test_untrusted_path_does_not_contribute_evidence(self):
        from repository_review import observed_reads
        result = {"role":"tool","tool_call_id":"r","content":
            "<content>\n2:     return 0\n</content>"}
        for path in ("../module.py","/another/module.py","not-in-source.py"):
            call = {"role":"assistant","tool_calls":[{"id":"r","function":{
                "name":"read","arguments":json.dumps({"file_path":path})}}]}
            self.assertEqual(observed_reads([call,result],SOURCES,root="/fixture"),{})
        call = {"role":"assistant","tool_calls":[{"id":"r","function":{
            "name":"read","arguments":json.dumps({"file_path":"/fixture/module.py"})}}]}
        self.assertEqual(observed_reads([call,result],SOURCES,root="/fixture"),{"module.py":{2}})
