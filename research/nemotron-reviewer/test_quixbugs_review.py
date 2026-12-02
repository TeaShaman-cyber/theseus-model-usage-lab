import hashlib
import http.client
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from family_calibration import PROFILES, exchange
from test_network_deadline import local_provider
from quixbugs_review import fixtures, plan, prompt, source, wire, run, readback

class QuixReviewTests(unittest.TestCase):
    def test_blind_paired_corpus(self):
        cases,gold=fixtures()
        self.assertEqual(len(cases),24)
        self.assertEqual(len(gold),24)
        for family in {r['family'] for r in cases}:
            a,b=[r for r in cases if r['family']==family]
            self.assertEqual(a['contract'],b['contract'])
            self.assertEqual({gold[r['id']]['positive'] for r in (a,b)},{True,False})
            x,y=a['code'].splitlines(),b['code'].splitlines()
            self.assertEqual(len(x),len(y))
            diff=[i for i,(l,r) in enumerate(zip(x,y),1) if l!=r]
            self.assertEqual(diff,[gold[a['id']]['changed_line']])
            for r in (a,b):
                self.assertNotIn(r['id'],prompt(r['id']))
                self.assertNotIn('correct_python_programs',prompt(r['id']))
                self.assertNotIn('Known witness:',prompt(r['id']))
        with self.assertRaises(ValueError):source('arbitrary')

    def test_exact_frozen_wires(self):
        rows=plan()
        self.assertEqual(len(rows),48)
        self.assertEqual(len({r['id'] for r in rows}),48)
        for pin in rows:
            raw=wire(pin['model'],pin['case'])
            self.assertEqual(hashlib.sha256(raw).hexdigest(),pin['wire_sha256'])
            b=json.loads(raw)
            self.assertEqual(b.pop('messages'),[{'role':'user','content':prompt(pin['case'])}])
            self.assertEqual(b,{**PROFILES[pin['model']],'stream':True,'stream_options':{'include_usage':True},'temperature':1,'top_p':.95,'response_format':{'type':'json_object'}})

    def test_loopback_and_custody(self):
        with tempfile.TemporaryDirectory() as d, local_provider('normal') as server:
            class Loopback(http.client.HTTPConnection):
                def __init__(self,_host,timeout):
                    super().__init__('127.0.0.1',server.server_port,timeout=timeout)
            root=Path(d)/'run'
            with patch('family_calibration.http.client.HTTPSConnection',Loopback):
                self.assertEqual(run(root)['status'],'COMPLETE')
                self.assertEqual(server.requests,48)
                with self.assertRaises(FileExistsError):run(root)
            r=readback(root)
            self.assertEqual(len(r['rows']),48)
            self.assertTrue(all(x['completed'] and x['custody_verified'] for x in r['rows']))

    def test_provider_stop_no_retry(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'run'
            with patch('quixbugs_review.exchange',return_value={'http':429,'completed':False}) as call:
                r=run(root)
                self.assertEqual(call.call_count,2)
                self.assertEqual(r['status'],'STOPPED')
                self.assertEqual(r['stop_reason'],'provider_http_429')
                self.assertEqual(len(r['rows']),2)
