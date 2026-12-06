"""Explicit GLM profile uses existing subscription-only review transport."""
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from repository_relay import RepositoryBudget, RepositoryHandler
from repository_review import review_profile
from reviewer_telemetry import Recorder
from test_kimi_repository import kimi_request
from test_nanogpt_repository import USAGE

GLM="z-ai/glm-5.4:thinking"

class GLMRepositoryTests(unittest.TestCase):
    def test_explicit_high_profile_preserves_tools_and_history(self):
        body=kimi_request()
        body.update(model=GLM,parallel_tool_calls=True)
        b=RepositoryBudget(Recorder(),output_cap=65536,provider="nanogpt",model=GLM)
        with patch("repository_relay.nano_subscription_usage",return_value=USAGE):
            self.assertEqual(b.admit(body)["model"],GLM)
            for bad in (kimi_request(),{**body,"reasoning_effort":"max"},{**body,"thinking":{"type":"enabled"}}):
                with self.assertRaises(ValueError):b.admit(bad)
        h=RepositoryHandler.__new__(RepositoryHandler)
        h.server=SimpleNamespace(budget=b)
        wire=json.loads(h.provider_payload(json.dumps(body)))
        self.assertEqual(wire,{**body,"stream_options":{"include_usage":True}})
        profile=review_profile(12345,output_cap=65536,model=GLM)
        self.assertIn("model: "+GLM,profile)
        self.assertIn("contextWindow: 1048576",profile)
        self.assertIn("reasoning: high",profile)
        self.assertNotIn("thinkingFormat: deepseek",profile)

    def test_paid_route_not_authorized(self):
        with self.assertRaises(ValueError):
            RepositoryBudget(Recorder(),output_cap=65536,model=GLM)
