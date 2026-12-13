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

class SummaryTest(unittest.TestCase):
    def test_summary_retains_invalid_and_neutral_and_pair_counts(self):
        from semantic_pilot import summarize
        rows = [
            {"case":"x","mode":"neutral","policy":None,"choice":"A","correct":None},
            {"case":"x","mode":"full","policy":"reflective","choice":"A","correct":True},
            {"case":"x","mode":"full","policy":"structured","choice":"B","correct":True},
            {"case":"y","mode":"full","policy":"reflective","choice":None,"correct":None},
            {"case":"y","mode":"full","policy":"structured","choice":"A","correct":False},
            {"case":"z","mode":"summary","policy":"reflective","choice":"B","correct":True},
        ]
        result = summarize(rows)
        self.assertEqual(result["neutral"], {"A":1,"B":0,"invalid":0})
        self.assertEqual(result["by_mode_policy"]["full"]["reflective"],
                         {"total":2,"correct":1,"invalid":1,"accuracy":0.5})
        self.assertEqual(result["paired"]["full"],
                         {"complete_pairs":2,"valid_pairs":1,"reversals":1,"both_correct":1})
        self.assertEqual(result["paired"]["summary"]["complete_pairs"],0)

    def test_wrong_direction_reversal_is_not_both_correct(self):
        from semantic_pilot import summarize
        rows = [
            {"case":"x","mode":"summary","policy":"reflective","choice":"B","correct":False},
            {"case":"x","mode":"summary","policy":"structured","choice":"A","correct":False},
        ]
        self.assertEqual(summarize(rows)["paired"]["summary"],
                         {"complete_pairs":1,"valid_pairs":1,"reversals":1,"both_correct":0})
