import hashlib
import http.client
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from cruxeval_cpu import prompt, plan as cpu_plan
from family_calibration import PROFILES
from test_network_deadline import local_provider
from cruxeval_nim import plan, wire, run, readback

class CruxNIMTests(unittest.TestCase):
    def test_exact_common_prompts_and_profiles(self):
        rows=plan()
        self.assertEqual(len(rows),34)
        self.assertEqual(len({r['id'] for r in rows}),34)
        for pin in rows:
            body=json.loads(wire(pin['model'],pin['case']))
            self.assertEqual(body.pop('messages'),[{'role':'user','content':prompt(pin['case'])}])
            self.assertEqual(body,{**PROFILES[pin['model']],'stream':True,'stream_options':{'include_usage':True},'temperature':1,'top_p':.95})
            self.assertEqual(hashlib.sha256(wire(pin['model'],pin['case'])).hexdigest(),pin['wire_sha256'])
            self.assertEqual(pin['prompt_sha256'],next(r['prompt_sha256'] for r in cpu_plan('qwen') if r['id']==pin['case']))
        with self.assertRaises(ValueError):wire('super','not-a-case')

    def test_full_loopback_and_replay(self):
        with tempfile.TemporaryDirectory() as d, local_provider('normal') as server:
            class Loopback(http.client.HTTPConnection):
                def __init__(self,_host,timeout):
                    super().__init__('127.0.0.1',server.server_port,timeout=timeout)
            root=Path(d)/'run'
            with patch('family_calibration.http.client.HTTPSConnection',Loopback):
                self.assertEqual(run(root)['status'],'COMPLETE')
                self.assertEqual(server.requests,34)
                with self.assertRaises(FileExistsError):run(root)
            r=readback(root)
            self.assertEqual(len(r['rows']),34)
            self.assertTrue(all(x['completed'] and x['custody_verified'] for x in r['rows']))
            self.assertFalse(any(x['quality']['correct'] for x in r['rows']))

    def test_stop_after_transport_failure(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'run'
            with patch('cruxeval_nim.exchange',return_value={'http':200,'completed':False,'transport_error':True}) as call:
                result=run(root)
                self.assertEqual(call.call_count,2)
                self.assertEqual(result['status'],'STOPPED')
                self.assertEqual(result['stop_reason'],'transport_error')
