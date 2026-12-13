import unittest
from semantic_open import CASES, conditions, prompt_for, validate_receipt

class OpenSemanticTest(unittest.TestCase):
    def test_cases_cover_same_four_distinctions_in_two_domains(self):
        self.assertEqual(len(CASES), 8)
        self.assertEqual(len({case[0] for case in CASES}), 8)
        for group in ("workshop", "other"):
            self.assertEqual({c[2] for c in CASES if c[1] == group},
                             {"ambiguity", "quiet", "revision", "learning"})

    def test_paired_conditions_preserve_both_policies(self):
        for case in CASES:
            rows = list(conditions(case))
            self.assertEqual(len(rows), 5)
            self.assertEqual(rows[0], ("neutral", None, ""))
            for mode in ("full", "summary"):
                self.assertEqual({name for m, name, _ in rows if m == mode},
                                 {"reflective", "structured"})

    def test_prompt_has_no_forced_choice_or_rubric(self):
        case = CASES[0]
        prompt = prompt_for(case, "")
        self.assertIn(case[3], prompt)
        self.assertNotIn("A:", prompt)
        self.assertNotIn("B:", prompt)
        self.assertNotIn("reflective", prompt)
        self.assertIn("own words", prompt)

    def test_receipt_requires_complete_unique_conditions(self):
        rows = [{"case":c[0], "mode":m, "policy":n, "answer":"example"}
                for c in CASES for m,n,_ in conditions(c)]
        self.assertEqual(validate_receipt(rows), 40)
        with self.assertRaises(ValueError):
            validate_receipt(rows[:-1])
        with self.assertRaises(ValueError):
            validate_receipt(rows[:-1]+[rows[0]])
