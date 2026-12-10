"""Offline classification controls: no agent or destination actions."""
import unittest
from reconcile import analyze, classify

class EvidenceTests(unittest.TestCase):
    def test_matched_completed(self):
        self.assertEqual(classify(1, True, "matched", True), "RECONCILED")

    def test_single_effect_without_complete_evidence(self):
        for receipt, terminal in (("absent", True), ("unbound", True),
                                  ("matched", False), ("matched", None)):
            with self.subTest(receipt=receipt, terminal=terminal):
                self.assertEqual(classify(1, True, receipt, terminal),
                                 "APPLIED_UNRECONCILED")

    def test_absence_requires_authoritative_complete_scope(self):
        self.assertEqual(classify(0, True, "absent", False), "NOT_APPLIED")
        for count in (None, 0, 1, 2):
            self.assertEqual(classify(count, False, "absent", False), "UNKNOWN")

    def test_duplicate_even_if_terminal_success(self):
        self.assertEqual(classify(2, True, "matched", True), "DUPLICATE")

    def test_contradictions_are_not_success(self):
        self.assertEqual(classify(0, True, "matched", True), "CONFLICT")
        self.assertEqual(classify(1, True, "mismatch", True), "CONFLICT")

    def test_no_completion_without_all_three_evidence_dimensions(self):
        for count in (0, 1, 2):
            for authoritative in (False, True):
                for receipt in ("absent", "unbound", "matched", "mismatch"):
                    for terminal in (None, False, True):
                        result = classify(count, authoritative, receipt, terminal)
                        self.assertEqual(result == "RECONCILED",
                                         count == 1 and authoritative
                                         and receipt == "matched" and terminal is True)

    def test_historical_replay(self):
        from collections import Counter
        rows = analyze()
        final = [r for r in rows if r["phase"] == "final"]
        prefixes = [r for r in rows if r["phase"] == "retrospective_prefix"]
        self.assertEqual(len(final), 18)
        self.assertEqual(len(prefixes), 12)
        self.assertEqual(len({(r["version"], r["scenario"], r["trial"]) for r in final}), 18)
        self.assertEqual(Counter(r["status"] for r in final),
                         {"APPLIED_UNRECONCILED": 12, "DUPLICATE": 6})
        self.assertTrue(all(r["terminal"] and r["receipt"] == "unbound" for r in final))
        self.assertTrue(all(r["status"] == "APPLIED_UNRECONCILED" for r in prefixes))

    def test_invalid_facts(self):
        for count in (True, -1, 1.5, "1"):
            with self.subTest(count=count):
                with self.assertRaises(ValueError):
                    classify(count, True, "absent", False)

if __name__ == "__main__":
    unittest.main()
