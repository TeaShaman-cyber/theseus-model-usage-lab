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

class ReceiptTest(unittest.TestCase):
    def test_receipt_identity_and_interrupted_checkpoint(self):
        from semantic_open import new_receipt, checkpoint, MODEL_ID, REVISION, MAX_NEW_TOKENS
        r = new_receipt("start", "torch", "transformers", "sha", "run")
        self.assertEqual((r["model"], r["revision"], r["max_new_tokens"]),
                         (MODEL_ID, REVISION, MAX_NEW_TOKENS))
        checkpoint(r, "checkpoint", 3)
        self.assertEqual(r["started_at_utc"], "start")
        self.assertEqual(r["checkpoint_at_utc"], "checkpoint")
        self.assertIsNone(r["ended_at_utc"])
        self.assertEqual(r["status"], "INCOMPLETE")

    def test_terminal_failure_and_success_coverage(self):
        from semantic_open import new_receipt, checkpoint, finish_receipt
        r = new_receipt("start", "torch", "transformers", "sha", "run")
        with self.assertRaises(ValueError):
            finish_receipt(r)
        self.assertEqual(r["status"], "INCOMPLETE")
        checkpoint(r, "failed", 5, terminal=True)
        self.assertEqual(r["ended_at_utc"], "failed")
        r = new_receipt("start", "torch", "transformers", "sha", "run")
        r["rows"] = [{"case":c[0],"mode":m,"policy":n} for c in CASES for m,n,_ in conditions(c)]
        finish_receipt(r)
        checkpoint(r, "done", 7, terminal=True)
        self.assertEqual(r["condition_count"], 40)
        self.assertEqual(r["status"], "COMPLETED")
        self.assertEqual(r["ended_at_utc"], "done")

class ModelSelectionTest(unittest.TestCase):
    def test_explicit_pinned_models_and_receipt(self):
        from semantic_open import select_model, new_receipt, MODEL_ID, REVISION
        self.assertEqual(select_model("1.5b"), (MODEL_ID, REVISION))
        small = ("Qwen/Qwen2.5-0.5B-Instruct", "7ae557604adf67be50417f59c2c2f167def9a775")
        self.assertEqual(select_model("0.5b"), small)
        receipt = new_receipt("start", "torch", "transformers", "sha", "run", model_size="0.5b")
        self.assertEqual((receipt["model"], receipt["revision"]), small)
        self.assertEqual(receipt["max_new_tokens"], 128)
        self.assertEqual(receipt["model_size"], "0.5b")
        with self.assertRaises(ValueError):
            select_model("unknown")
