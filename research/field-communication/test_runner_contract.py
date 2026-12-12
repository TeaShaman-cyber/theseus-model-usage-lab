import unittest
from pathlib import Path

from run_open_model import STAGE_A_ARMS, STAGE_A_METRICS, STAGE_A_SCHEMA, receipt_output_path, utc_now_iso


class RunnerContractTest(unittest.TestCase):
    def test_utc_timestamp_is_timezone_aware(self):
        stamp = utc_now_iso()
        self.assertTrue(stamp.endswith("+00:00"))

    def test_stage_a_v3_protocol_declares_oracle_controls(self):
        self.assertEqual(STAGE_A_SCHEMA, "theseus.field-communication.stage-a.v3")
        self.assertEqual(
            STAGE_A_ARMS,
            (
                "no_channel",
                "full_text",
                "oracle_compact",
                "corrupted_oracle_compact",
                "capsule",
                "corrupted_capsule",
            ),
        )

        self.assertEqual(
            set(STAGE_A_METRICS),
            {"original_recovery", "codec_fidelity"},
        )

    def test_receipt_path_is_fixed_and_not_caller_controlled(self):
        self.assertEqual(
            receipt_output_path(),
            Path("research/field-communication/.stage-a.json"),
        )


if __name__ == "__main__":
    unittest.main()
