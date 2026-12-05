"""Recover presentation without relaxing evidence validation."""
import json
import unittest
from repository_final import evaluate_final, repair_once

SOURCES={"module.py":"def add(a,b):\n    return a-b\n"}
TARGETS=set(SOURCES)
OBSERVED={"module.py":{1,2}}
FINDING={"path":"module.py","line":2,"quote":"    return a-b","trigger":"add(2,3)","expected":"5","observed":"-1"}
RAW=json.dumps({"findings":[FINDING],"unresolved":[]})
BAD=RAW.replace("    return a-b","return a")

def evaluate(raw):
    return evaluate_final(raw,SOURCES,TARGETS,OBSERVED)

class FinalTests(unittest.TestCase):
    def test_exact_json_and_fenced_json_have_same_review(self):
        strict=evaluate(RAW)
        fenced=evaluate("Summary follows.\n```json\n"+RAW+"\n```\n")
        self.assertEqual(strict["review"],fenced["review"])
        self.assertEqual(strict["normalization"],"none")
        self.assertEqual(fenced["normalization"],"single_fence")
        self.assertIsNone(fenced["diagnostic"])

    def test_ambiguous_or_duplicate_fields_are_not_accepted(self):
        for raw in (RAW+"\n```json\n"+RAW+"\n```",
                    "```json\n"+RAW+"\n```\n```json\n"+RAW+"\n```",
                    '{"findings":[],"findings":[],"unresolved":[]}',
                    "```json\n"+RAW+"\n```\n{}"):
            with self.subTest(raw=raw):
                self.assertIsNone(evaluate(raw)["review"])

    def test_anchor_error_supplies_verified_line_without_rewriting(self):
        decision=evaluate(BAD)
        self.assertIsNone(decision["review"])
        self.assertIn("finding anchor",decision["diagnostic"])
        self.assertIn("return a-b",decision["diagnostic"])

    def test_one_repair_keeps_original_and_validates_corrected(self):
        calls=[]
        def resume(prompt):
            calls.append(prompt)
            return RAW
        result=repair_once(BAD,evaluate,resume)
        self.assertEqual(result["status"],"COMPLETED")
        self.assertEqual(result["initial_text"],BAD)
        self.assertEqual(result["corrected_text"],RAW)
        self.assertEqual(len(calls),1)
        self.assertEqual(result["review"]["findings"],[FINDING])

    def test_invalid_repair_cannot_loop_or_be_clean(self):
        calls=[]
        result=repair_once(BAD,evaluate,lambda prompt:(calls.append(prompt) or BAD))
        self.assertEqual(result["status"],"INCOMPLETE")
        self.assertIsNone(result["review"])
        self.assertEqual(len(calls),1)

    def test_normalization_needs_no_model_call(self):
        def forbidden(prompt):
            self.fail("unnecessary model call")
        result=repair_once("```json\n"+RAW+"\n```",evaluate,forbidden)
        self.assertEqual(result["status"],"COMPLETED")
        self.assertIsNone(result["corrected_text"])

    def test_partial_coverage_is_not_repaired_as_format(self):
        raw=json.dumps({"findings":[],"unresolved":["missing evidence"]})
        result=repair_once(raw,evaluate,lambda _:self.fail("coverage is separate"))
        self.assertEqual(result["review"]["coverage"],"PARTIAL")
