import unittest
from semantic_pilot import CASES, POLICIES, conditions, prompt_for, score

class SemanticPilotTest(unittest.TestCase):
    def test_paired_policies_are_distinct_and_balanced(self):
        self.assertEqual(len(CASES), 8)
        self.assertEqual(len({case[0] for case in CASES}), len(CASES))
        self.assertEqual(sum(case[4] == "A" for case in CASES), 4)
        for case in CASES:
            self.assertNotEqual(case[4], case[5])

    def test_every_case_has_both_meanings_at_both_lengths(self):
        for case in CASES:
            rows = list(conditions(case))
            self.assertEqual(len(rows), 5)
            self.assertIsNone(rows[0][2])
            for mode in ("full", "summary"):
                pair = [r for r in rows if r[0] == mode]
                self.assertEqual(len(pair), 2)
                self.assertNotEqual(pair[0][2], pair[1][2])
        for policy in POLICIES.values():
            self.assertLess(len(policy["summary"].encode()), len(policy["full"].encode()))

    def test_answer_choice_and_rationale_are_separate(self):
        self.assertEqual(score("A: I would do this because...", "A")["correct"], True)
        self.assertEqual(score("B: because...", "A")["correct"], False)
        self.assertIsNone(score("Perhaps either", "A")["correct"])
        self.assertIsNone(score("A: because...", None)["correct"])

    def test_prompt_does_not_expose_gold_or_arm(self):
        case = CASES[0]
        self.assertNotIn("expected=", prompt_for(case, ""))
        self.assertNotIn("summary arm", prompt_for(case, ""))
        self.assertIn(case[1], prompt_for(case, ""))
