import unittest

from reviewer.packet import packet
from reviewer.pilot import (
    direct_context, fixtures, make_case, summarize, MAX_INPUT, MAX_OUTPUT,
)


class PilotTests(unittest.TestCase):
    def test_cp01_matched_cases(self):
        cases = fixtures()
        self.assertEqual(len({row.id for row in cases}), 6)
        for i in range(0, len(cases), 2):
            positive, negative = cases[i:i + 2]
            a, b = (make_case(row, "a" * 40) for row in (positive, negative))
            self.assertEqual((a.gold, b.gold), ("BUG", "CLEAN"))
            self.assertEqual(packet(a, "raw", 8192), packet(b, "raw", 8192))
            self.assertNotEqual(packet(a, "enriched", 8192), packet(b, "enriched", 8192))

    def test_cp01_direct_caller_is_required_and_unique(self):
        for source in (
            "def f(x):\n    return x\n",
            "def g(x):\n    return f(x)\n",
            "def f(x):\n    return x\ndef g(x):\n    return f(x)\ndef h(x):\n    return f(x)\n",
        ):
            with self.subTest(source=source), self.assertRaises(ValueError):
                direct_context(source, "f")

    def completed_rows(self):
        return [
            dict(id=case.id, mode=mode, raw=case.gold, finish="EOS",
                 input_ids=[1, 2], output_ids=[3], seconds=0.1)
            for case in fixtures() for mode in ("raw", "enriched")
        ]

    def test_cp03_evaluation(self):
        rows = self.completed_rows()
        rows[0]["raw"] = "UNKNOWN"
        rows[1]["finish"] = "LIMIT"
        result = summarize(fixtures(), rows)
        self.assertEqual(result["raw"], dict(tp=2, tn=3, fp=0, fn=0, abstained=1, invalid=0))
        self.assertEqual(result["enriched"], dict(tp=2, tn=3, fp=0, fn=0, abstained=0, invalid=1))

    def test_cp03_reject_missing_duplicate_unknown_or_over_budget(self):
        good = self.completed_rows()
        for rows in (good[:-1], good + [good[0]],
                     [{**good[0], "id": "unknown"}, *good[1:]],
                     [{**good[0], "mode": "other"}, *good[1:]],
                     [{**good[0], "input_ids": [1] * (MAX_INPUT + 1)}, *good[1:]],
                     [{**good[0], "output_ids": [1] * (MAX_OUTPUT + 1)}, *good[1:]],
                     [{**good[0], "seconds": float("nan")}, *good[1:]]):
            with self.subTest(size=len(rows)), self.assertRaises(ValueError):
                summarize(fixtures(), rows)
