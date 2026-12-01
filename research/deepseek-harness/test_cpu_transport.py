import json
import unittest
from unittest.mock import patch

from cpu_transport import CPUHandler, MODEL, payload, transport_matches


class CPUTransportTests(unittest.TestCase):
    def test_only_local_fixed_provider_and_bounded_body(self):
        wire = json.loads(payload(b'{"model":"native","messages":[{"role":"user","content":"fixture"}],"stream":true,"max_tokens":2048,"thinking":{"type":"disabled"}}'))
        self.assertEqual(wire['model'], MODEL)
        self.assertEqual(wire['max_tokens'], 64)
        self.assertTrue(wire['stream'])
        self.assertEqual(wire['messages'], [{'role':'user','content':'fixture'}])
        self.assertNotIn('thinking',wire)
        with patch('cpu_transport.http.client.HTTPConnection') as conn:
            object.__new__(CPUHandler).provider_connection()
            conn.assert_called_once_with('127.0.0.1',18080,timeout=45)
        self.assertEqual(object.__new__(CPUHandler).provider_path(), '/v1/chat/completions')

    def test_transport_comparison_not_semantic_judgment(self):
        self.assertTrue(transport_matches('not the desired answer','not the desired answer'))
        self.assertFalse(transport_matches('missing suffix','missing'))
        self.assertFalse(transport_matches('',''))

    def test_cpu_payload_rejects_tools(self):
        with self.assertRaises(ValueError):
            payload(b'{"messages":[],"tools":[{"type":"function"}]}')
