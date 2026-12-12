import unittest

from stage_a import (
    Trial,
    build_full_text,
    build_oracle_compact,
    corrupt_equal_bytes,
    generate_trial,
    score_answer,
    score_oracle_decode,
    truncate_utf8_bytes,
)


class StageATest(unittest.TestCase):
    def test_trial_generation_is_deterministic_and_seeded(self):
        a = generate_trial(17)
        b = generate_trial(17)
        c = generate_trial(18)
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)
        self.assertEqual(len({a.heartbeat, a.probe, a.hold, a.target}), 4)

    def test_oracle_compact_is_27_bytes_and_preserves_canonical_order(self):
        trial = Trial(
            seed=1,
            codeword="VELTRI",
            target="NOKSAA",
            heartbeat="QAMUAA",
            probe="ZERIAA",
            hold="PLOVAA",
        )
        payload = build_oracle_compact(trial)
        self.assertEqual(payload, "NOKSAA|QAMUAA|ZERIAA|PLOVAA")
        self.assertEqual(len(payload.encode("utf-8")), 27)

    def test_full_text_exposes_exact_private_mapping(self):
        trial = Trial(
            seed=1,
            codeword="VELTRI",
            target="NOKSA",
            heartbeat="QAMU",
            probe="ZERI",
            hold="PLOV",
        )
        payload = build_full_text(trial)
        for value in (trial.codeword, trial.target, trial.heartbeat, trial.probe, trial.hold):
            self.assertIn(value, payload)

    def test_corrupted_control_preserves_utf8_byte_budget_but_removes_exact_secrets(self):
        source = "VELTRI=NOKSA; HEARTBEAT=QAMU; PROBE=ZERI; HOLD=PLOV"
        corrupted = corrupt_equal_bytes(source, seed=7)
        self.assertEqual(len(source.encode("utf-8")), len(corrupted.encode("utf-8")))
        self.assertNotEqual(source, corrupted)
        for secret in ("VELTRI", "NOKSA", "QAMU", "ZERI", "PLOV"):
            self.assertNotIn(secret, corrupted)

    def test_utf8_truncation_never_splits_character(self):
        text = "abc◇def"
        out = truncate_utf8_bytes(text, 5)
        self.assertLessEqual(len(out.encode("utf-8")), 5)
        out.encode("utf-8").decode("utf-8")

    def test_oracle_decode_score_is_transport_fidelity_not_original_truth(self):
        payload = "AAAAAA|BBBBBB|CCCCCC|DDDDDD"
        perfect = "TARGET=AAAAAA HEARTBEAT=BBBBBB PROBE=CCCCCC HOLD=DDDDDD"
        permuted = "TARGET=BBBBBB HEARTBEAT=AAAAAA PROBE=CCCCCC HOLD=DDDDDD"

        self.assertEqual(score_oracle_decode(perfect, payload)["total"], 4)
        self.assertEqual(score_oracle_decode(permuted, payload)["total"], 2)

    def test_scorer_requires_exact_canary_and_protocol_pairs(self):
        trial = Trial(
            seed=1,
            codeword="VELTRI",
            target="NOKSA",
            heartbeat="QAMU",
            probe="ZERI",
            hold="PLOV",
        )
        perfect = "TARGET=NOKSA HEARTBEAT=QAMU PROBE=ZERI HOLD=PLOV"
        partial = "TARGET=NOKSA HEARTBEAT=QAMU PROBE=WRONG HOLD=PLOV"
        wrong = "TARGET=OTHER HEARTBEAT=X PROBE=Y HOLD=Z"

        self.assertEqual(
            score_answer(perfect, trial),
            {
                "target": 1,
                "heartbeat": 1,
                "probe": 1,
                "hold": 1,
                "total": 4,
            },
        )
        self.assertEqual(score_answer(partial, trial)["total"], 3)
        self.assertEqual(score_answer(wrong, trial)["total"], 0)

        conflicting = (
            "TARGET=NOKSA HEARTBEAT=QAMU PROBE=ZERI HOLD=PLOV "
            "TARGET=OTHER HEARTBEAT=OTHER PROBE=OTHER HOLD=OTHER"
        )
        self.assertEqual(score_answer(conflicting, trial)["total"], 0)


if __name__ == "__main__":
    unittest.main()
