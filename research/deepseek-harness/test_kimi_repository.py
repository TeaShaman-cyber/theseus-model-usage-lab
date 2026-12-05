"""Explicit Kimi profile must not inherit DeepSeek-specific wire fields."""
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from repository_relay import RepositoryBudget, RepositoryHandler
from repository_review import review_profile
from reviewer_telemetry import Recorder
from test_nanogpt_repository import USAGE, request

KIMI = "moonshotai/kimi-k2.7-code"


def kimi_request():
    body = request()
    body.update(model=KIMI, reasoning_effort="high")
    body.pop("thinking")
    return body


class KimiRepositoryTests(unittest.TestCase):
    def test_explicit_subscription_profile(self):
        b = RepositoryBudget(Recorder(), output_cap=65536, provider="nanogpt", model=KIMI)
        with patch("repository_relay.nano_subscription_usage", return_value=USAGE):
            self.assertEqual(b.admit(kimi_request())["model"], KIMI)
        with patch("repository_relay.nano_subscription_usage", return_value=USAGE):
            for invalid in (request(), {**kimi_request(), "thinking":{"type":"enabled"}},
                            {**kimi_request(), "reasoning_effort":"low"}):
                with self.assertRaises(ValueError):
                    b.admit(invalid)

    def test_no_implicit_model_switch(self):
        with self.assertRaises(ValueError):
            RepositoryBudget(Recorder(), output_cap=65536, model=KIMI)
        with self.assertRaises(ValueError):
            RepositoryBudget(Recorder(), output_cap=65536, provider="nanogpt", model="other")

    def test_wire_and_profile(self):
        h = RepositoryHandler.__new__(RepositoryHandler)
        h.server = SimpleNamespace(budget=SimpleNamespace(provider="nanogpt", model=KIMI))
        body = kimi_request()
        body["messages"].append({"role":"assistant","reasoning_content":"fixture"})
        wire = json.loads(h.provider_payload(json.dumps(body)))
        self.assertEqual(wire["model"], KIMI)
        self.assertEqual(wire["messages"], body["messages"])
        self.assertEqual(wire["reasoning_effort"], "high")
        self.assertNotIn("thinking", wire)
        profile = review_profile(12345, output_cap=65536, model=KIMI)
        self.assertIn("model: "+KIMI, profile)
        self.assertIn("contextWindow: 262144", profile)
        self.assertNotIn("thinkingFormat: deepseek", profile)
        self.assertIn("reasoning: high", profile)
