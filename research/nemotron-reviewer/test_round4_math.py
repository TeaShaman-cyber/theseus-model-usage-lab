import hashlib
import http.client
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from family_calibration import PROFILES
from test_network_deadline import local_provider
from round4_math import fixtures,plan,prompt,wire,run,readback,ROOT
from round4_gold import build_cases,audit

class Round4MathTests(unittest.TestCase):
    def test_frozen_complete_finite_domains(self):
        cases,gold=build_cases()
        self.assertEqual(len(cases),16)
        self.assertEqual(json.loads(json.dumps([cases,gold])),list(fixtures()))
        result=audit()
        self.assertEqual(json.loads(json.dumps(result)),json.loads((ROOT/'audit.json').read_text()))
        for r in result['rows']:
            self.assertEqual(r['mismatches']>0,gold[r['id']]['positive'])
        for r in result['rarity']:
            self.assertGreater(r['dense_fraction'],r['sparse_fraction']*5)
        for r in result['interaction']:
            self.assertGreater(r['compensated'],0)
            self.assertGreater(r['a_only_wrong'],0)
            self.assertGreater(r['b_only_wrong'],0)
            self.assertGreater(r['ab_wrong'],0)
            self.assertEqual(r['ab_wrong'],r['a_only_wrong']+r['b_only_wrong'])

    def test_exact_paired_sources(self):
        cases,gold=fixtures()
        for case in cases:
            g=gold[case['id']]
            base=next(c for c in cases if c['family']==case['family'] and gold[c['id']]['domain']==g['domain'] and not gold[c['id']]['positive'])
            self.assertEqual(case['contract'],base['contract'])
            a,b=base['code'].splitlines(),case['code'].splitlines()
            self.assertEqual(len(a),len(b))
            self.assertEqual([i for i,(l,r) in enumerate(zip(a,b),1) if l!=r],g['changed_lines'])
        for family in {c['family'] for c in cases if gold[c['id']]['block']=='rarity'}:
            for variant in ('00','A'):
                a,b=[c for c in cases if c['family']==family and gold[c['id']]['variant']==variant]
                self.assertEqual(a['code'],b['code'])
                self.assertNotEqual(a['contract'],b['contract'])

    def test_exact_requests(self):
        rows=plan()
        self.assertEqual(len(rows),32)
        self.assertEqual(len({r['id'] for r in rows}),32)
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
                self.assertEqual(server.requests,32)
                with self.assertRaises(FileExistsError):run(root)
            r=readback(root)
            self.assertEqual(len(r['rows']),32)
            self.assertTrue(all(x['completed'] and x['custody_verified'] for x in r['rows']))

    def test_stop_no_retry(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'run'
            with patch('round4_math.exchange',return_value={'http':429,'completed':False}) as call:
                r=run(root)
                self.assertEqual(call.call_count,2)
                self.assertEqual(r['status'],'STOPPED')
                self.assertEqual(len(r['rows']),2)
