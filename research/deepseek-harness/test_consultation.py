"""Offline contract tests: no external model calls."""

import io
import json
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
        exporter = patch(
            "consultation.export",
            create=True,
            return_value={"grafana": 200, "langfuse": 200},
        )
        self.exporter = exporter.start()
        self.addCleanup(exporter.stop)

    def run_once(self, name="test"):
        with patch("consultation._connection", return_value=self.connection):
            return consultation.run(
                self.root,
                name,
                "google/gemini-4-neon",
                "Public question",
                authorized=True,
            )

    def test_consultation_exports_metadata_after_durable_receipt(self):
        def export(payload):
            self.assertTrue(
                (self.root / "test" / "consultation-receipt.json").is_file()
            )
            self.assertTrue((self.root / "test" / "provider-final.json").is_file())
            spans = payload["resourceSpans"][0]["scopeSpans"][0]["spans"]
            attrs = {item["key"]: item["value"] for item in spans[0]["attributes"]}
            self.assertEqual(spans[0]["name"], "consultation.generation")
            self.assertEqual(spans[0]["status"]["code"], 1)
            self.assertEqual(attrs["gen_ai.usage.input_tokens"]["intValue"], "12")
            self.assertEqual(attrs["gen_ai.usage.output_tokens"]["intValue"], "3")
            serialized = json.dumps(payload)
            for forbidden in ("Public question", '"answer"', "gen-test"):
                self.assertNotIn(forbidden, serialized)
            return {"grafana": 200, "langfuse": 200}

        self.exporter.side_effect = export
        self.assertEqual(self.run_once()["status"], "COMPLETED")
        self.exporter.assert_called_once()
        saved = json.loads((self.root / "test" / "telemetry-receipt.json").read_bytes())
        self.assertEqual(saved["export"]["grafana"], 200)
        self.assertEqual(consultation.trace(self.root, "test"), saved)
        self.exporter.assert_called_once()

    def test_incomplete_stream_exports_error_not_success(self):
        self.response.readline.side_effect = io.BytesIO(
            SSE.split(b"data: [DONE]")[0]
        ).readline
        self.assertEqual(self.run_once()["status"], "INCOMPLETE")
        self.exporter.assert_called_once()
        span = self.exporter.call_args.args[0]["resourceSpans"][0]["scopeSpans"][0][
            "spans"
        ][0]
        self.assertEqual(span["status"]["code"], 2)

    def test_export_failure_does_not_change_completed_answer(self):
        self.exporter.side_effect = OSError("collector unavailable")
        self.assertEqual(self.run_once()["status"], "COMPLETED")
        self.assertEqual(consultation.recover(self.root, "test")["answer"], "answer")
        self.assertEqual(self.connection.request.call_count, 1)
        self.assertEqual(
            consultation.trace(self.root, "test")["export_error"], "OSError"
        )

    def test_backfill_validates_custody_and_reuses_trace_identity(self):
        self.run_once()
        saved = self.root / "test" / "telemetry-receipt.json"
        original = json.loads(saved.read_bytes())
        saved.unlink()
        with patch(
            "consultation._connection", side_effect=AssertionError("no inference")
        ):
            rebuilt = consultation.trace(self.root, "test")
        self.assertEqual(rebuilt["trace_id"], original["trace_id"])
        saved.unlink()
        (self.root / "test" / "provider-response.sse").write_bytes(b"corrupt")
        with self.assertRaises(ValueError):
            consultation.trace(self.root, "test")
        self.assertEqual(self.exporter.call_count, 2)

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

    def test_subscription_route_captures_response(self):
        with (
            patch("consultation._admit_subscription") as admission,
            patch(
                "consultation._connection", return_value=self.connection
            ) as connection,
        ):
            result = consultation.run(
                self.root,
                "nano",
                "deepseek/deepseek-v4.1-flash-1017:thinking",
                "Public question",
                provider="nanogpt",
                authorized=True,
            )
        admission.assert_called_once_with("deepseek/deepseek-v4.1-flash-1017:thinking")
        connection.assert_called_once_with("nanogpt")
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(consultation.recover(self.root, "nano")["provider"], "nanogpt")
        wire = json.loads((self.root / "nano" / "provider-request.json").read_bytes())
        self.assertNotIn("provider", wire)
        self.assertEqual(wire["reasoning_effort"], "medium")

    def test_glm_consultation_uses_supported_effort(self):
        with (
            patch("consultation._admit_subscription"),
            patch("consultation._connection", return_value=self.connection),
        ):
            result = consultation.run(
                self.root,
                "glm",
                "z-ai/glm-5.4:thinking",
                "Public question",
                provider="nanogpt",
                authorized=True,
            )
        wire = json.loads((self.root / "glm" / "provider-request.json").read_bytes())
        self.assertEqual(wire["reasoning_effort"], "high")
        self.assertEqual(result["status"], "COMPLETED")

    def test_subscription_denial_prevents_dispatch(self):
        with (
            patch(
                "consultation._admit_subscription",
                side_effect=ValueError("not included"),
            ),
            patch(
                "consultation._connection",
                side_effect=AssertionError("network forbidden"),
            ),
            self.assertRaises(ValueError),
        ):
            consultation.run(
                self.root,
                "nano",
                "deepseek/deepseek-v4.1-flash-1017:thinking",
                "Public question",
                provider="nanogpt",
                authorized=True,
            )
        self.assertFalse((self.root / "nano").exists())

    def test_catalog_membership_is_required(self):
        with (
            patch("consultation.nano_subscription_usage", return_value={}),
            patch("consultation.require_subscription") as guard,
            patch("consultation.urllib.request.urlopen") as catalog,
        ):
            catalog.return_value.__enter__.return_value = io.BytesIO(b'{"data":[]}')
            with self.assertRaisesRegex(ValueError, "not in current subscription"):
                consultation._admit_subscription(
                    "deepseek/deepseek-v4.1-flash-1017:thinking"
                )
        guard.assert_called_once_with({})

    def test_subscription_policy_failure_precedes_catalog_lookup(self):
        with (
            patch("consultation.nano_subscription_usage", return_value={}),
            patch(
                "consultation.urllib.request.urlopen",
                side_effect=AssertionError("catalog forbidden"),
            ),
            self.assertRaisesRegex(ValueError, "subscription-only admission denied"),
        ):
            consultation._admit_subscription(
                "deepseek/deepseek-v4.1-flash-1017:thinking"
            )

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
