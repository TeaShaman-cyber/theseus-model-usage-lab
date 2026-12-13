import unittest
from internal_memory import TRAIN, MODES, evaluation_plan, validate_coverage
from semantic_open import CASES

class InternalMemoryTest(unittest.TestCase):
    def test_training_situations_are_disjoint_and_contrasted(self):
        self.assertEqual(len(TRAIN), 4)
        self.assertEqual(len({x[0] for x in TRAIN}), 4)
        self.assertTrue(all(a != b for _, a, b in TRAIN))
        self.assertFalse(set(x[0] for x in TRAIN) & {c[3] for c in CASES})

    def test_all_held_out_cases_share_exact_same_prompt(self):
        plan = list(evaluation_plan())
        self.assertEqual(len(plan), 24)
        for case in CASES:
            rows = [r for r in plan if r[0] == case[0]]
            self.assertEqual({r[1] for r in rows}, set(MODES))
            self.assertEqual(len({r[2] for r in rows}), 1)
            self.assertIn("(Not supplied.)", rows[0][2])

    def test_incomplete_or_duplicate_receipt_rejected(self):
        rows = [{"case":c,"mode":m} for c,m,_ in evaluation_plan()]
        self.assertEqual(validate_coverage(rows),24)
        with self.assertRaises(ValueError):
            validate_coverage(rows[:-1])
        with self.assertRaises(ValueError):
            validate_coverage(rows[:-1]+[rows[0]])

    def test_supervision_includes_end_of_answer(self):
        from internal_memory import target_token_ids
        self.assertEqual(target_token_ids([1, 2], 3), [1, 2, 3])
        with self.assertRaises(ValueError):
            target_token_ids([1, 2], None)
