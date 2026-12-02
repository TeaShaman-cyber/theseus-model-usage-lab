import hashlib
import http.client
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from cpu_schema_calibration import task
from numerical_pairs import wire as baseline_wire
from numerical_readback import verify_row
from family_calibration import exchange
from test_network_deadline import local_provider
from nim_schema_calibration import wire, plan, run, verify_plan

class NIMSchemaTests(unittest.TestCase):
    def test_exact_common_task_and_frozen_controls(self):
        rows=plan()
        self.assertEqual(len(rows),24)
        self.assertEqual(len({r['id'] for r in rows}),24)
        verify_plan(rows)
        for r in rows:
            model,case,arm=(r[k] for k in ('model','case','arm'))
            old=baseline_wire(model,case,'numbered-text')
            new=wire(model,case,arm)
            if arm=='original': self.assertEqual(old,new)
            a,b=json.loads(old),json.loads(new)
            self.assertEqual(b.pop('messages'),[{'role':'user','content':task(case,arm)}])
            a.pop('messages')
            self.assertEqual(a,b)
            self.assertEqual(hashlib.sha256(new).hexdigest(),r['wire_sha256'])
        with self.assertRaises(ValueError): verify_plan(rows[:-1])

    def test_loopback_exact_wire_and_replay(self):
        with tempfile.TemporaryDirectory() as d, local_provider('normal') as server:
            class Loopback(http.client.HTTPConnection):
                def __init__(self,_host,timeout):
                    super().__init__('127.0.0.1',server.server_port,timeout=timeout)
            root=Path(d)
            with patch('family_calibration.http.client.HTTPSConnection',Loopback):
                for r in plan():
                    row=exchange(root/r['id'],r['model'],'numerical-schema:'+r['arm']+':'+r['case'],representation='numbered-text')
                    self.assertTrue(row['completed'])
                    self.assertTrue(verify_row(root,{'plan':r,'result':row})['custody_verified'])
            self.assertEqual(server.requests,24)

    def test_stop_and_preserve_receipts(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'run'
            with patch('nim_schema_calibration.exchange',return_value={'http':429,'completed':False}) as call:
                result=run(root)
                self.assertEqual(call.call_count,2)
                self.assertEqual(result['status'],'STOPPED')
                self.assertEqual(result['stop_reason'],'provider_http_429')
                self.assertEqual(len(result['rows']),2)
                self.assertEqual(json.loads((root/'result.json').read_text()),result)
                with self.assertRaises(FileExistsError):run(root)
                self.assertEqual(call.call_count,2)

    def test_readback_recovers_individual_receipt_before_snapshot(self):
        from nim_schema_calibration import readback, MANIFEST
        with tempfile.TemporaryDirectory() as d, local_provider('normal') as server:
            class Loopback(http.client.HTTPConnection):
                def __init__(self,_host,timeout):
                    super().__init__('127.0.0.1',server.server_port,timeout=timeout)
            root=Path(d)
            pin=plan()[0]
            (root/'result.json').write_text(json.dumps({
                'status':'RUNNING','planned':24,'rows':[],'stop_reason':None,
                'manifest_sha256':hashlib.sha256(MANIFEST.read_bytes()).hexdigest()}))
            with patch('family_calibration.http.client.HTTPSConnection',Loopback):
                exchange(root/pin['id'],pin['model'],'numerical-schema:'+pin['arm']+':'+pin['case'],representation='numbered-text')
            result=readback(root)
            self.assertEqual(len(result['rows']),1)
            self.assertEqual(result['recovered'],[pin['id']])
            self.assertEqual(len(result['unresolved']),23)
            self.assertTrue(result['rows'][0]['custody_verified'])
