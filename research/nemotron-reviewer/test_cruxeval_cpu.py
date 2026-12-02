import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from cruxeval_cpu import MODELS, plan, score, prompt, execute, collect

class CruxCPUTests(unittest.TestCase):
    def test_literal_not_code(self):
        for raw in ('1+2','f(1)','True','[3]','`3`','3 extra'):
            self.assertFalse(score(raw,'3',True)['correct'])
        self.assertTrue(score(' 3\n','3',True)['correct'])
        self.assertTrue(score('[1, -2]','[1,-2]',True)['correct'])
        self.assertFalse(score('[True]','[1]',True)['correct'])
        self.assertFalse(score('3','3',False)['correct'])
        self.assertFalse(score('9'*4097,'3',True)['valid'])

    def test_frozen_plan(self):
        for model in MODELS:
            rows=plan(model)
            self.assertEqual(len(rows),17)
            self.assertEqual(len({r['id'] for r in rows}),17)
            for r in rows:
                t=prompt(r['id'])
                self.assertEqual(r['prompt_sha256'],hashlib.sha256(t.encode()).hexdigest())
                self.assertNotIn('output:',t.lower())
        with self.assertRaises(ValueError):prompt('other')

    def test_replay_and_missing_shard(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            receipts=[]
            def fake(pin):
                return {'prompt_sha256':pin['prompt_sha256'],
                        'request_sha256':pin['wire_sha256'],
                        'raw':'0','transport_complete':True}
            for model in MODELS:
                with patch('cruxeval_cpu.measure',side_effect=fake):
                    path=root/(model+'.json')
                    receipts.append(execute(model,path))
                    with self.assertRaises(FileExistsError):execute(model,path)
            r=collect(receipts)
            self.assertEqual((r['planned'],r['recorded'],r['completed']),(51,51,51))
            self.assertEqual(collect(receipts[:-1])['recorded'],34)
            with self.assertRaises(ValueError):collect(receipts+receipts[:1])
            receipts[0]['rows'][0]['result']['request_sha256']='bad'
            with self.assertRaises(ValueError):collect(receipts)
