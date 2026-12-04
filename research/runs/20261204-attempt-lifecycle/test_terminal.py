import json
from pathlib import Path
import tempfile
import unittest
from terminal import record, classify


class TerminalTest(unittest.TestCase):
    def test_exit_zero_is_not_response_completion(self):
        self.assertEqual(classify({'service_result': 'success', 'exit_code': 'exited', 'exit_status': '0'}, False), 'NO_RESPONSE_RECEIPT')

    def test_response_requires_separate_validation(self):
        self.assertEqual(classify({'service_result': 'success', 'exit_code': 'exited', 'exit_status': '0'}, True), 'RESPONSE_PRESENT_UNVERIFIED')

    def test_failure_retains_response_candidate(self):
        self.assertEqual(classify({'service_result': 'timeout', 'exit_code': 'killed', 'exit_status': 'TERM'}, True), 'RESPONSE_PRESENT_UNVERIFIED')

    def test_missing_service_terminal_is_unknown(self):
        self.assertEqual(classify(None, False), 'UNKNOWN')

    def test_empty_service_status_is_unknown(self):
        self.assertEqual(classify({"service_result": None, "exit_code": None, "exit_status": None}, False), "UNKNOWN")

    def test_exclusive_terminal_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)
            env = dict(SERVICE_RESULT='success', EXIT_CODE='exited', EXIT_STATUS='0', SECRET='not retained')
            record(path, env)
            raw = (path/'process-terminal.json').read_bytes()
            self.assertEqual(json.loads(raw), {'service_result': 'success', 'exit_code': 'exited', 'exit_status': '0'})
            with self.assertRaises(FileExistsError):
                record(path, dict(SERVICE_RESULT='timeout'))
            self.assertEqual((path/'process-terminal.json').read_bytes(), raw)
