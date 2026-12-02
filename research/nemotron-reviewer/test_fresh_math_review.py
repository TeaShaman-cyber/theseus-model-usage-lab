import hashlib
import http.client
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from family_calibration import PROFILES
from test_network_deadline import local_provider
from fresh_math_review import fixtures,plan,prompt,wire,run,readback
from fresh_math_gold import audit, build_cases
from fresh_math_review import ROOT

class FreshMathTests(unittest.TestCase):
    def test_exhaustive_finite_domains(self):
        rows=audit()
        self.assertEqual(json.loads(json.dumps(build_cases())),list(fixtures()))
        self.assertEqual(json.loads(json.dumps(rows)),json.loads((ROOT/'exhaustive-audit.json').read_text()))
        self.assertEqual(len(rows),12)
        for r in rows:
            self.assertGreater(r['inputs'],0)
            if r['positive']:
                self.assertGreater(r['mismatches'],0)
                self.assertIsNotNone(r['first_witness'])
            else:
                self.assertEqual(r['mismatches'],0)

    def test_blind_pairs_and_wires(self):
        cases,gold=fixtures()
        self.assertEqual(len(cases),12)
        for family in {r['family'] for r in cases}:
            a,b=[r for r in cases if r['family']==family]
            self.assertEqual(a['contract'],b['contract'])
            self.assertEqual({gold[r['id']]['positive'] for r in (a,b)},{True,False})
            x,y=a['code'].splitlines(),b['code'].splitlines()
            self.assertEqual(len(x),len(y))
            self.assertEqual([i for i,(l,r) in enumerate(zip(x,y),1) if l!=r],[gold[a['id']]['changed_line']])
        rows=plan()
        self.assertEqual(len(rows),24)
        self.assertEqual(len({r['id'] for r in rows}),24)
        for pin in rows:
            raw=wire(pin['model'],pin['case'])
            self.assertEqual(hashlib.sha256(raw).hexdigest(),pin['wire_sha256'])
            b=json.loads(raw)
            self.assertEqual(b.pop('messages'),[{'role':'user','content':prompt(pin['case'])}])
            self.assertNotIn(pin['case'],prompt(pin['case']))
            self.assertEqual(b,{**PROFILES[pin['model']],'stream':True,'stream_options':{'include_usage':True},'temperature':1,'top_p':.95,'response_format':{'type':'json_object'}})

    def test_loopback_and_custody(self):
        with tempfile.TemporaryDirectory() as d, local_provider('normal') as server:
            class Loopback(http.client.HTTPConnection):
                def __init__(self,_host,timeout):
                    super().__init__('127.0.0.1',server.server_port,timeout=timeout)
            root=Path(d)/'run'
            with patch('family_calibration.http.client.HTTPSConnection',Loopback):
                self.assertEqual(run(root)['status'],'COMPLETE')
                self.assertEqual(server.requests,24)
                with self.assertRaises(FileExistsError):run(root)
            r=readback(root)
            self.assertEqual(len(r['rows']),24)
            self.assertTrue(all(x['completed'] and x['custody_verified'] for x in r['rows']))

    def test_stop_no_retry(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'run'
            with patch('fresh_math_review.exchange',return_value={'http':429,'completed':False}) as call:
                r=run(root)
                self.assertEqual(call.call_count,2)
                self.assertEqual(r['status'],'STOPPED')
                self.assertEqual(len(r['rows']),2)
