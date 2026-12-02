import json
from types import SimpleNamespace
import unittest

from cpu_transport import NIMLightningHandler, transport_profile
from nemotron_profile import JSONReviewHandler


class JSONProfileTests(unittest.TestCase):
    def test_only_json_mode_changes(self):
        for case in ('receipt-old', 'receipt-fixed'):
            profile = transport_profile('nvidia-nim-lightning', case=case)
            wire = json.dumps({'messages':[{'role':'user','content':profile.prompt}], 'tools':[]}).encode()
            server = SimpleNamespace(budget=SimpleNamespace(profile=profile))
            baseline = object.__new__(NIMLightningHandler)
            candidate = object.__new__(JSONReviewHandler)
            baseline.server = candidate.server = server
            before = json.loads(baseline.provider_payload(wire))
            after = json.loads(candidate.provider_payload(wire))
            self.assertEqual(after.pop('response_format'), {'type':'json_object'})
            self.assertEqual(before, after)
            self.assertTrue(after['chat_template_kwargs']['enable_thinking'])
            self.assertNotIn('response_format', json.loads(baseline.provider_payload(wire)))

    def test_existing_no_tool_boundary_is_preserved(self):
        profile = transport_profile('nvidia-nim-lightning', case='receipt-old')
        handler = object.__new__(JSONReviewHandler)
        handler.server = SimpleNamespace(budget=SimpleNamespace(profile=profile))
        with self.assertRaises(ValueError):
            handler.provider_payload(json.dumps({'messages':[{'role':'user','content':profile.prompt}], 'tools':[{'type':'function'}]}).encode())
