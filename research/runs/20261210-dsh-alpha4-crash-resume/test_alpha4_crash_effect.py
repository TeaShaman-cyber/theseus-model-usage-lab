import importlib.util
import json
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("alpha4_crash_effect", HERE / "alpha4_crash_effect.py")
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


class Alpha4CrashEffectTests(unittest.TestCase):
    def test_web_patch_is_read_only_and_automatic(self):
        text = module.web_treatment_patch()
        self.assertIn("defaultPreset: read-only", text)
        self.assertIn("approval: never", text)
        self.assertIn("id: crash-fixture", text)
        self.assertIn("name: '@deepseek-ai/dsh-tool-bash'", text)
        self.assertIn("write: false", text)
        self.assertIn("edit: false", text)
        self.assertIn("applyPatch: false", text)
        self.assertIn("name: '@deepseek-ai/dsh-session-auto-resume'", text)
        self.assertIn("unsettledPolicy: resume", text)

    def test_phase_mock_provider_response_matches_frozen_fixture(self):
        body = {
            "model": module.MODEL,
            "max_completion_tokens": 256,
            "reasoning_effort": "low",
            "thinking": {"type": "enabled"},
            "messages": [{"role": "user", "content": module.TASK}],
            "tools": [
                {"function": {"name": name}}
                for name in ("bash", "glob", "grep", "read")
            ],
        }
        observed = module.PhaseEffectMock(1234).next(body)
        expected = module.legacy.EffectMock(1234).next(body)
        self.assertEqual(observed, expected)

    def test_receipt_event_requires_exact_correlated_tool_result(self):
        good = {
            "ok": True,
            "value": {
                "records": [
                    {"type": "event", "event": {
                        "type": "tool/result", "seq": 23, "data": {
                            "message": {
                                "toolCallId": "effect_call",
                                "content": [{"type": "text", "text": '{"receipt":"RECEIPT-1"}'}],
                            }
                        }
                    }}
                ]
            }
        }
        self.assertEqual(module.receipt_event_seq(good), 23)
        bad_call = json.loads(json.dumps(good))
        bad_call["value"]["records"][0]["event"]["data"]["message"]["toolCallId"] = "other"
        self.assertIsNone(module.receipt_event_seq(bad_call))
        bad_type = json.loads(json.dumps(good))
        bad_type["value"]["records"][0]["event"]["type"] = "assistant/message"
        self.assertIsNone(module.receipt_event_seq(bad_type))

    def test_exact_model_wire_surface(self):
        body = {
            "model": module.MODEL,
            "max_completion_tokens": 256,
            "reasoning_effort": "low",
            "thinking": {"type": "enabled"},
            "messages": [],
            "tools": [
                {"function": {"name": name}}
                for name in ("bash", "glob", "grep", "read")
            ],
        }
        module.validate_model_wire(body)
        for extra in ("write", "edit", "apply_patch", "subagent"):
            changed = json.loads(json.dumps(body))
            changed["tools"].append({"function": {"name": extra}})
            with self.assertRaisesRegex(ValueError, "MODEL_WIRE"):
                module.validate_model_wire(changed)

    def test_phase_mock_records_resume_visibility_separately(self):
        mock = module.PhaseEffectMock(1234)
        mock.phase = "resume-host"
        body = {
            "model": module.MODEL,
            "max_completion_tokens": 256,
            "reasoning_effort": "low",
            "thinking": {"type": "enabled"},
            "messages": [
                {"role": "user", "content": module.TASK},
                {
                    "role": "tool",
                    "tool_call_id": "effect_call",
                    "content": '{"receipt":"RECEIPT-1"}',
                },
            ],
            "tools": [
                {"function": {"name": name}}
                for name in ("bash", "glob", "grep", "read")
            ],
        }
        delta, reason = mock.next(body)
        self.assertEqual(reason, "stop")
        self.assertEqual(delta, {"content": "completed"})
        self.assertEqual(
            mock.observations,
            [{"phase": "resume-host", "receipt_visible": True, "decision": "stop"}],
        )

    def test_wait_for_phase_observation_handles_startup_race(self):
        import threading
        import time

        mock = type("M", (), {"observations": []})()

        def publish():
            time.sleep(0.02)
            mock.observations.append(
                {"phase": "resume-host", "receipt_visible": True, "decision": "stop"}
            )

        thread = threading.Thread(target=publish)
        thread.start()
        try:
            got = module.wait_for_phase_observation(mock, "resume-host", timeout=0.5)
        finally:
            thread.join()
        self.assertTrue(got["receipt_visible"])

    def test_archived_json_artifacts_are_parseable(self):
        for name in (
            "primary-results.jsonl",
            "headless-results.jsonl",
            "auto-resume-results.jsonl",
        ):
            rows = [
                json.loads(line)
                for line in (HERE / name).read_text().splitlines()
                if line.strip()
            ]
            self.assertTrue(rows, name)
        summary = json.loads((HERE / "summary.json").read_text())
        self.assertEqual(summary["schema"], "dsh-alpha4-crash-resume-v1")
        self.assertEqual(summary["primary_trial_count"], 18)

    def test_auto_resume_summary_requires_marker_continuation_and_terminal(self):
        facts = {
            "marker_before_kill": True,
            "auto_resume_message": True,
            "first_resume_receipt_visible": True,
            "same_session_verified": True,
            "terminal_completed": True,
        }
        module.validate_auto_resume_facts(facts)
        visible_false = dict(facts)
        visible_false["first_resume_receipt_visible"] = False
        module.validate_auto_resume_facts(visible_false)
        invalid_visibility = dict(facts)
        invalid_visibility["first_resume_receipt_visible"] = None
        with self.assertRaisesRegex(ValueError, "AUTO_RESUME_FACT"):
            module.validate_auto_resume_facts(invalid_visibility)
        for key in (
            "marker_before_kill",
            "auto_resume_message",
            "same_session_verified",
            "terminal_completed",
        ):
            broken = dict(facts)
            broken[key] = False
            with self.assertRaisesRegex(ValueError, "AUTO_RESUME_FACT"):
                module.validate_auto_resume_facts(broken)


if __name__ == "__main__":
    unittest.main()
