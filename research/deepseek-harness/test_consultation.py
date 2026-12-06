"""Offline contract tests: no external model calls."""

import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import consultation

SSE = (
    b'data: {"id":"gen-test","choices":[{"index":0,"delta":{"content":"answer"},"finish_reason":"stop"}]}\n'
    b'data: {"choices":[],"usage":{"prompt_tokens":12,"completion_tokens":3,"cost":0.001}}\n'
    b"data: [DONE]\n"
)


class ConsultationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.response = Mock(wraps=io.BytesIO(SSE))
        self.response.status = 200
        self.response.getheader = Mock(return_value="text/event-stream")
        self.connection = Mock()
        self.connection.getresponse.return_value = self.response

    def run_once(self, name="test"):
        with patch("consultation._connection", return_value=self.connection):
            return consultation.run(
                self.root,
                name,
                "google/gemini-4-neon",
                "Public question",
                authorized=True,
            )

    def test_completed_answer_can_be_recovered_without_network(self):
        self.assertEqual(self.run_once()["status"], "COMPLETED")
        with patch(
            "consultation._connection", side_effect=AssertionError("network forbidden")
        ):
            self.assertEqual(
                consultation.recover(self.root, "test")["answer"], "answer"
            )
        self.assertEqual(self.connection.request.call_count, 1)

    def test_committed_answer_survives_missing_later_receipts(self):
        self.run_once()
        (self.root / "test" / "consultation-receipt.json").unlink()
        (self.root / "test" / "wire-terminal.json").unlink()
        with patch(
            "consultation._connection", side_effect=AssertionError("network forbidden")
        ):
            result = consultation.recover(self.root, "test")
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(result["answer"], "answer")

    def test_existing_id_prevents_second_dispatch(self):
        self.run_once()
        with self.assertRaises(FileExistsError):
            self.run_once()
        self.assertEqual(self.connection.request.call_count, 1)

    def test_partial_stream_is_not_completed_and_cannot_be_retried(self):
        self.response.readline.side_effect = io.BytesIO(
            SSE.split(b"data: [DONE]")[0]
        ).readline
        self.assertEqual(self.run_once()["status"], "INCOMPLETE")
        self.assertEqual(
            consultation.recover(self.root, "test")["status"], "INCOMPLETE"
        )
        with self.assertRaises(FileExistsError):
            self.run_once()
        self.assertEqual(self.connection.request.call_count, 1)

    def test_tampered_wire_is_rejected(self):
        self.run_once()
        (self.root / "test" / "provider-response.sse").write_bytes(b"corrupt")
        with self.assertRaises(ValueError):
            consultation.recover(self.root, "test")

    def test_no_authorization_means_no_dispatch(self):
        with (
            patch(
                "consultation._connection",
                side_effect=AssertionError("network forbidden"),
            ),
            self.assertRaises(PermissionError),
        ):
            consultation.run(self.root, "test", "google/gemini-4-neon", "question")
        self.assertFalse((self.root / "test").exists())

    def test_invalid_id_and_symlink_are_rejected(self):
        with self.assertRaises(ValueError):
            consultation.recover(self.root, "../escape")
        (self.root / "alias").symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(ValueError):
            consultation.recover(self.root, "alias")

    def test_ambiguous_dispatch_keeps_reservation(self):
        self.connection.request.side_effect = TimeoutError()
        self.assertEqual(self.run_once()["status"], "INCOMPLETE")
        with self.assertRaises(FileExistsError):
            self.run_once()
        self.assertEqual(self.connection.request.call_count, 1)
