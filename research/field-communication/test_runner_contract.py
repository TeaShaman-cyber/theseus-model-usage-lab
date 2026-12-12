import unittest
from pathlib import Path

from run_open_model import receipt_output_path


class RunnerContractTest(unittest.TestCase):
    def test_receipt_path_is_fixed_and_not_caller_controlled(self):
        self.assertEqual(
            receipt_output_path(),
            Path("/tmp/theseus-field-stage-a.json"),
        )


if __name__ == "__main__":
    unittest.main()
