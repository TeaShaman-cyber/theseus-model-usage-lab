import unittest
from pathlib import Path

from run_open_model import receipt_output_path


class RunnerContractTest(unittest.TestCase):
    def test_receipt_path_is_fixed_under_supervisor_directory(self):
        path = receipt_output_path({"RECEIPT_DIR": "/tmp/field-receipt"})
        self.assertEqual(path, Path("/tmp/field-receipt/stage-a.json"))

    def test_receipt_directory_is_required(self):
        with self.assertRaises(RuntimeError):
            receipt_output_path({})


if __name__ == "__main__":
    unittest.main()
