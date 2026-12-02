import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from cpu_quality import wire_payload
from cpu_schema_calibration import task
from qwen_coder_calibration import MODELS, schedule, payload, execute, collect

class CoderCalibrationTests(unittest.TestCase):
    def test_matched_profiles_and_prompt(self):
        for model in MODELS:
            for family in ('coverage','median','allocation'):
                rows=schedule(model,family)
                self.assertEqual(len(rows),4)
                self.assertEqual([x['profile'] for x in rows[:2]], [x['profile'] for x in rows[2:]][::-1])
                for r in rows:
                    t=task(r['case'],'typed')
                    self.assertEqual(r['prompt_sha256'],hashlib.sha256(t.encode()).hexdigest())
                    native=json.dumps({'messages':[{'role':'user','content':t}]}).encode()
                    base=wire_payload(native)
                    w=payload(native,model,r['profile'])
                    self.assertEqual(r['wire_sha256'],hashlib.sha256(w).hexdigest())
                    if r['profile']=='greedy':
                        self.assertEqual(w,base)
                    else:
                        b=json.loads(w)
                        self.assertEqual(b['repeat_penalty'],1.05 if model=='coder05' else 1.1)
                        self.assertEqual((b['temperature'],b['top_p'],b['top_k'],b['min_p']),(.7,.8,20,0))
                        for k in ('top_p','top_k','repeat_penalty','min_p'):
                            b.pop(k)
                        b['temperature']=0
                        self.assertEqual(b,json.loads(base))

    def test_finite_shards_and_replay(self):
        with tempfile.TemporaryDirectory() as d:
            rows=[]
            for model in MODELS:
                for family in ('coverage','median','allocation'):
                    def fake(pin):
                        return {'prompt_sha256':pin['prompt_sha256'],'request_sha256':pin['wire_sha256'],'raw':'{"verdict":"UNKNOWN","findings":[]}', 'transport_complete':True}
                    with patch('qwen_coder_calibration.measure',side_effect=fake):
                        rows.append(execute(model,family,Path(d)/f'{model}-{family}.json'))
            result=collect(rows)
            self.assertEqual((result['planned'],result['recorded'],result['transport_complete']),(36,36,36))
            self.assertEqual(collect(rows[:-1])['recorded'],32)
            with self.assertRaises(ValueError):collect(rows+rows[:1])
            rows[0]['rows'][0]['result']['request_sha256']='bad'
            with self.assertRaises(ValueError):collect(rows)
