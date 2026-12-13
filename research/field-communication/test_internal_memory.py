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

    def test_receipt_terminal_states(self):
        from internal_memory import finish_receipt, fail_receipt
        receipt = {"status": "INCOMPLETE", "rows": []}
        with self.assertRaises(ValueError):
            finish_receipt(receipt)
        self.assertEqual(receipt["status"], "INCOMPLETE")
        receipt["rows"] = [{"case":c,"mode":m} for c,m,_ in evaluation_plan()]
        finish_receipt(receipt)
        self.assertEqual(receipt["condition_count"], 24)
        self.assertEqual(receipt["status"], "COMPLETED")
        fail_receipt(receipt, OSError("write failed"))
        self.assertEqual(receipt["status"], "INCOMPLETE")
        self.assertEqual(receipt["error_class"], "OSError")

    def test_atomic_terminal_receipt(self):
        import json
        import tempfile
        from pathlib import Path
        from internal_memory import save_receipt
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "internal-memory.json"
            receipt = {"status":"INCOMPLETE", "ended_at_utc":None}
            save_receipt(path, receipt, "t1", 1)
            self.assertIsNone(json.loads(path.read_text())["ended_at_utc"])
            save_receipt(path, receipt, "t2", 2, terminal=True)
            self.assertEqual(json.loads(path.read_text())["ended_at_utc"], "t2")
            self.assertFalse(path.with_suffix(".tmp").exists())
