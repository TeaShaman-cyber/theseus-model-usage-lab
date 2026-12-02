import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from coder_calibration import MODELS, PROFILES, plan, payload, execute, collect
from cpu_schema_calibration import schedule, task
from cpu_quality import wire_payload

class CoderCalibrationTests(unittest.TestCase):
    def test_matched_profiles_and_task_identity(self):
        for model in MODELS:
            for family in ('coverage','median','allocation'):
                for profile in PROFILES:
                    rows=plan(model,profile,family)
                    self.assertEqual(len(rows),4)
                    self.assertEqual([{k:r[k] for k in ('case','arm','prompt_sha256','source_sha256')} for r in rows],schedule(family))
                    for r in rows:
                        prompt=task(r['case'],r['arm'])
                        native=json.dumps({'messages':[{'role':'user','content':prompt}]}).encode()
                        baseline=wire_payload(native)
                        actual=payload(native,model,profile)
                        if profile=='greedy':self.assertEqual(actual,baseline)
                        else:
                            a,b=json.loads(baseline),json.loads(actual)
                            self.assertEqual(b.pop('repeat_penalty'),1.05 if model=='coder05' else 1.1)
                            self.assertEqual(b.pop('top_k'),20)
                            self.assertEqual(b.pop('top_p'),.8)
                            self.assertEqual(b.pop('min_p'),0)
                            self.assertEqual(b.pop('temperature'),.7)
                            a.pop('temperature')
                            self.assertEqual(a,b)
                        self.assertEqual(r['wire_sha256'],hashlib.sha256(actual).hexdigest())
    def test_partial_and_exact_wire(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'receipt.json'
            def fake(_,prompt,arm,handler):
                native=json.dumps({'messages':[{'role':'user','content':prompt}]}).encode()
                wire=handler.provider_payload(None,native)
                return {'prompt_sha256':hashlib.sha256(prompt.encode()).hexdigest(),
                        'request_sha256':hashlib.sha256(wire).hexdigest(),'raw':'{"verdict":"UNKNOWN","findings":[]}',
                        'transport_complete':True}
            with patch('coder_calibration.run_prompt',side_effect=fake):
                r=execute('coder05','author','coverage',root)
                self.assertEqual(len(r['rows']),4)
                self.assertEqual(r['status'],'COMPLETE')
                self.assertEqual(r,json.loads(root.read_text()))
                with self.assertRaises(FileExistsError):execute('coder05','author','coverage',root)
            a=collect([r])
            self.assertEqual(a['planned'],72)
            self.assertEqual(a['recorded'],4)
            self.assertEqual(a['status'],'PARTIAL_SCHEDULE')
            self.assertEqual(len(a['unresolved']),68)
            with self.assertRaises(ValueError):collect([r,r])
            r['rows'][0]['result']['request_sha256']='bad'
            with self.assertRaises(ValueError):collect([r])
