import unittest
from review_response import complete_review, focused_prompt


class ReviewResponseTests(unittest.TestCase):
    def test_retry_only_on_truncation(self):
        calls = []

        def send(prompt, limit):
            calls.append((prompt, limit))
            return {"choices": [{"finish_reason": "length" if limit == 384 else "stop"}]}

        self.assertEqual(len(complete_review(send, "code")), 2)
        self.assertEqual(calls, [("code", 384), ("code", 768)])

    def test_finished_response_not_retried(self):
        result = complete_review(lambda p, n: {"choices": [{"finish_reason": "stop"}]}, "code")
        self.assertEqual(len(result), 1)

    def test_prompt_does_not_include_case_id_or_oracle(self):
        prompt = focused_prompt(dict(id="SECRET", question="Does it run?", evidence="if x", gold="BUG"))
        self.assertIn("Does it run?", prompt)
        self.assertIn("if x", prompt)
        self.assertNotIn("SECRET", prompt)
        self.assertNotIn("BUG", prompt)
