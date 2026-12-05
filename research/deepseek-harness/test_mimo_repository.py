"""Explicit MiMo profile retains subscription and native read-only admission."""
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from repository_relay import RepositoryBudget, RepositoryHandler
from repository_review import review_profile
from reviewer_telemetry import Recorder
from test_kimi_repository import kimi_request
from test_nanogpt_repository import USAGE

MIMO = "xiaomi/mimo-v2.6-pro"

class MiMoRepositoryTests(unittest.TestCase):
    def test_explicit_model_and_serial_provider_tools(self):
        body = kimi_request()
        body["model"] = MIMO
        b = RepositoryBudget(Recorder(), output_cap=65536, provider="nanogpt", model=MIMO)
        with patch("repository_relay.nano_subscription_usage", return_value=USAGE):
            self.assertEqual(b.admit(body)["model"], MIMO)
            for bad in (kimi_request(), {**body,"reasoning_effort":"low"}, {**body,"thinking":{"type":"enabled"}}):
                with self.assertRaises(ValueError): b.admit(bad)
        h = RepositoryHandler.__new__(RepositoryHandler)
        h.server = SimpleNamespace(budget=b)
        wire = json.loads(h.provider_payload(json.dumps(body)))
        self.assertEqual(wire["model"], MIMO)
        self.assertEqual(wire["reasoning_effort"], "high")
        self.assertIs(wire["parallel_tool_calls"], False)
        self.assertNotIn("thinking", wire)
        self.assertEqual(wire["tools"], body["tools"])
        self.assertEqual(wire["messages"], body["messages"])
        profile = review_profile(12345, output_cap=65536, model=MIMO)
        self.assertIn("model: "+MIMO, profile)
        self.assertIn("contextWindow: 1048576", profile)
        self.assertNotIn("thinkingFormat: deepseek", profile)

    def test_no_implicit_paid_model(self):
        with self.assertRaises(ValueError):
            RepositoryBudget(Recorder(),output_cap=65536,model=MIMO)
