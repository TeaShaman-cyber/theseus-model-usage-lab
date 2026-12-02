"""Loopback qualification of frozen requests through the existing transport."""
import hashlib
import http.client
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from family_calibration import exchange
from numerical_pairs import CASES, wire
from test_network_deadline import local_provider


class NumericalTransportTests(unittest.TestCase):
    def test_exact_frozen_wires_and_terminal_controls(self):
        manifest = json.loads((Path(__file__).resolve().parents[1] /
                               'runs/20261202-numerical-review-corpus/manifest.json').read_text())
        for terminal in ('normal', 'partial-done'):
            with tempfile.TemporaryDirectory() as d, local_provider(terminal) as server:
                class Loopback(http.client.HTTPConnection):
                    def __init__(self, _host, timeout):
                        super().__init__('127.0.0.1', server.server_port, timeout=timeout)

                rows = manifest['requests'] if terminal == 'normal' else manifest['requests'][:1]
                with patch('family_calibration.http.client.HTTPSConnection', Loopback):
                    for i, expected in enumerate(rows):
                        folder = Path(d) / str(i)
                        result = exchange(folder, expected['model'], 'numerical:' + expected['case'],
                                          representation=expected['representation'])
                        request = (folder / 'provider-request.json').read_bytes()
                        self.assertEqual(request, wire(expected['model'], expected['case'], expected['representation']))
                        self.assertEqual(hashlib.sha256(request).hexdigest(), expected['wire_sha256'])
                        self.assertEqual(result['source_sha256'], expected['source_sha256'])
                        self.assertEqual(result['prompt_sha256'], expected['prompt_sha256'])
                        self.assertEqual(result['completed'], terminal == 'normal')
                        self.assertEqual((folder / 'provider-final.json').exists(), terminal == 'normal')
                self.assertEqual(server.requests, len(rows))

    def test_reject_unsupported_context_before_transport(self):
        with tempfile.TemporaryDirectory() as d, patch('family_calibration.http.client.HTTPSConnection') as conn:
            for case, kwargs in (('numerical:bad', {}), ('numerical:' + CASES[0], {'json_mode': False}),
                                 ('numerical:' + CASES[0], {'producer_evidence': True})):
                with self.assertRaises(ValueError):
                    exchange(Path(d) / 'not-created', 'super', case, **kwargs)
            conn.assert_not_called()
