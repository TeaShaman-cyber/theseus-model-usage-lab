import hashlib
import http.client
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from family_calibration import PROFILES
from test_network_deadline import local_provider
from round5_math import fixtures,plan,prompt,wire,run,readback,ROOT
from round5_gold import build_cases,audit

class Round5MathTests(unittest.TestCase):
    def test_exact_finite_audit(self):
        cases,gold=build_cases()
        self.assertEqual(len(cases),11)
        self.assertEqual(json.loads(json.dumps([cases,gold])),list(fixtures()))
        result=audit()
        self.assertEqual(json.loads(json.dumps(result)),json.loads((ROOT/'audit.json').read_text()))
        self.assertEqual(result['total_case_inputs'],11264)
        self.assertEqual({(r['family'],r['variant']):r['mismatches'] for r in result['rows']},
          {('rounding','00'):0,('rounding','C1'):440,('rounding','C2'):440,('rounding','C12'):0,
           ('rounding','U1'):672,('rounding','U2'):672,('rounding','U12'):892,
           ('squares','00'):0,('squares','A'):1023,('squares','B'):1024,('squares','AB'):1})
        for r in result['rows']:
            self.assertEqual(r['mismatches']>0,gold[r['id']]['positive'])
        self.assertEqual(result['unequal_both_active'],452)
        self.assertEqual(result['unequal_neither_single_restores'],452)
        self.assertEqual(result['near_failure_inputs'],[[0]])

    def test_aligned_changes(self):
        cases,gold=fixtures()
        for c in cases:
            g=gold[c['id']]
            base=next(z for z in cases if z['family']==c['family'] and gold[z['id']]['variant']=='00')
            self.assertEqual(c['contract'],base['contract'])
            a,b=base['code'].splitlines(),c['code'].splitlines()
            self.assertEqual(len(a),len(b))
            self.assertEqual([i for i,(l,r) in enumerate(zip(a,b),1) if l!=r],g['changed_lines'])
        full=next(g for g in gold.values() if g['variant']=='C12')
        self.assertFalse(full['positive'])
        self.assertEqual(len(full['changed_lines']),2)

    def test_exact_requests(self):
        rows=plan()
        self.assertEqual(len(rows),22)
        self.assertEqual(len({r['id'] for r in rows}),22)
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
                self.assertEqual(server.requests,22)
                with self.assertRaises(FileExistsError):run(root)
            r=readback(root)
            self.assertEqual(len(r['rows']),22)
            self.assertTrue(all(x['completed'] and x['custody_verified'] for x in r['rows']))

    def test_stop_no_retry(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'run'
            with patch('round5_math.exchange',return_value={'http':429,'completed':False}) as call:
                r=run(root)
                self.assertEqual(call.call_count,2)
                self.assertEqual(r['status'],'STOPPED')
                self.assertEqual(len(r['rows']),2)
