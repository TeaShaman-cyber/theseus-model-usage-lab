import json
import unittest

from reviewer.packet import Case, packet, evaluate


class PacketTests(unittest.TestCase):
    def case(self, **changes):
        values = dict(revision="a" * 40, diff="+return x", evidence="caller: café", gold="BUG")
        values.update(changes)
        return Case(**values)

    def test_rp01_paired_input_no_oracle(self):
        case = self.case()
        raw = json.loads(packet(case, "raw", 1000))
        enriched = json.loads(packet(case, "enriched", 1000))
        self.assertEqual(raw, {"revision": case.revision, "diff": case.diff})
        self.assertEqual(enriched, {**raw, "evidence": case.evidence})

    def test_rp01_invalid_case(self):
        for changes in ({"revision": "HEAD"}, {"diff": ""}, {"gold": "UNKNOWN"},
                        {"evidence": None}, {"diff": 12}, {"gold": []}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                packet(self.case(**changes), "raw", 1000)

    def test_rp02_exact_utf8_budget(self):
        case = self.case()
        data = packet(case, "enriched", 1000)
        self.assertIn("café".encode(), data)
        self.assertEqual(packet(case, "enriched", len(data)), data)
        with self.assertRaises(ValueError):
            packet(case, "enriched", len(data) - 1)
        for mode, limit in (("other", 1000), ("raw", True), ("raw", -1)):
            with self.assertRaises(ValueError):
                packet(case, mode, limit)

    def test_rp03_outcomes_and_abstention(self):
        self.assertEqual(evaluate([
            ("BUG", "BUG"), ("CLEAN", "CLEAN"), ("BUG", "CLEAN"),
            ("CLEAN", "BUG"), ("CLEAN", "UNKNOWN"), ("BUG", "BUG\n"),
            ("CLEAN", None),
        ]), {"tp": 1, "tn": 1, "fp": 1, "fn": 1, "abstained": 1, "invalid": 2})

    def test_rp03_reject_invalid_oracle(self):
        with self.assertRaises(ValueError):
            evaluate([("UNKNOWN", "CLEAN")])
