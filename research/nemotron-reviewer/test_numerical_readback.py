import http.client
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from family_calibration import exchange
from numerical_run import plan, MANIFEST_SHA
from numerical_readback import readback
from test_network_deadline import local_provider


class NumericalReadbackTests(unittest.TestCase):
    def test_completed_and_incomplete_capture_and_tamper(self):
        for terminal in ('normal', 'partial-done'):
            with tempfile.TemporaryDirectory() as d, local_provider(terminal) as server:
                root = Path(d)
                class Loopback(http.client.HTTPConnection):
                    def __init__(self, _host, timeout):
                        super().__init__('127.0.0.1', server.server_port, timeout=timeout)
                rows = []
                with patch('family_calibration.http.client.HTTPSConnection', Loopback):
                    for pin in plan()[:2]:
                        result = exchange(root / pin['id'], pin['model'], 'numerical:' + pin['case'],
                                          representation=pin['representation'])
                        rows.append({'plan': pin, 'result': result})
                snapshot = {'status': 'RUNNING', 'planned': 48, 'rows': rows,
                            'manifest_sha256': MANIFEST_SHA}
                (root / 'result.json').write_text(json.dumps(snapshot))
                verified = readback(root)
                self.assertEqual(len(verified['rows']), 2)
                self.assertTrue(all(r['custody_verified'] for r in verified['rows']))
                self.assertEqual(sum(r['completed'] for r in verified['rows']), 2 if terminal == 'normal' else 0)
                bad = root / rows[0]['plan']['id'] / 'provider-response.sse'
                bad.write_bytes(bad.read_bytes() + b'changed')
                with self.assertRaises(ValueError):
                    readback(root)
