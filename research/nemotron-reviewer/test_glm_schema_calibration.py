import hashlib
import http.client
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from cpu_schema_calibration import task
from family_calibration import exchange
from test_network_deadline import local_provider
from glm_schema_calibration import plan, wire, run, readback

class GLMSchemaTests(unittest.TestCase):
    def test_fixed_common_tasks(self):
        rows=plan()
        self.assertEqual(len(rows),12)
        self.assertEqual(len({r['id'] for r in rows}),12)
        for pin in rows:
            raw=wire(pin['case'],pin['arm'])
            self.assertEqual(hashlib.sha256(raw).hexdigest(),pin['wire_sha256'])
            b=json.loads(raw)
            self.assertEqual(b.pop('messages'),[{'role':'user','content':task(pin['case'],pin['arm'])}])
            self.assertEqual(b,{'model':'z-ai/glm-5.3-flash','max_tokens':16384,'temperature':.5,'top_p':1,'seed':0,'stream':True})
        with self.assertRaises(ValueError):wire('unknown','typed')

    def test_actual_loopback_replay(self):
        with tempfile.TemporaryDirectory() as d, local_provider('normal') as server:
            class Loopback(http.client.HTTPConnection):
                def __init__(self,_host,timeout):
                    super().__init__('127.0.0.1',server.server_port,timeout=timeout)
            root=Path(d)/'run'
            with patch('family_calibration.http.client.HTTPSConnection',Loopback):
                r=run(root)
                self.assertEqual(r['status'],'COMPLETE')
                self.assertEqual(server.requests,12)
                with self.assertRaises(FileExistsError):run(root)
            verified=readback(root)
            self.assertEqual(len(verified['rows']),12)
            self.assertTrue(all(x['completed'] and x['custody_verified'] for x in verified['rows']))

    def test_stop_after_refusal(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'run'
            with patch('glm_schema_calibration.exchange',return_value={'http':429,'completed':False}) as call:
                r=run(root)
                self.assertEqual(call.call_count,1)
                self.assertEqual(r['status'],'STOPPED')
                self.assertEqual(r['stop_reason'],'provider_http_429')
                self.assertEqual(len(r['rows']),1)
