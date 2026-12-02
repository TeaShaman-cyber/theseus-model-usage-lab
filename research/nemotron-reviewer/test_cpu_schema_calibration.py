import hashlib
import unittest
from unittest.mock import patch
import tempfile
from pathlib import Path
import json

from numerical_pairs import prompt
from cpu_schema_calibration import task, schedule, execute, combine, verify


class CPUSchemaCalibrationTests(unittest.TestCase):
    def test_only_instruction_changes(self):
        for family in ('coverage', 'median', 'allocation'):
            rows = schedule(family)
            self.assertEqual(len(rows), 4)
            self.assertEqual(len({(r['case'],r['arm']) for r in rows}), 4)
            self.assertEqual([r['arm'] for r in rows[:2]], [r['arm'] for r in reversed(rows[2:])])
            for row in rows:
                base = prompt(row['case'], 'numbered-text')
                self.assertEqual(task(row['case'],'original'), base)
                self.assertEqual(task(row['case'],'typed').replace(
                    '\nThe line value must be a JSON integer, not a string or a copied line label. The findings field must always be a JSON array, including [] for UNKNOWN.\n','\n',1), base)
                self.assertEqual(row['prompt_sha256'], hashlib.sha256(task(row['case'],row['arm']).encode()).hexdigest())

    def test_runs_every_slot_and_refuses_duplicate_root(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)/'receipt.json'
            def fake(_binary, task_text, arm):
                self.assertEqual(arm,'direct')
                return {'prompt_sha256':hashlib.sha256(task_text.encode()).hexdigest(),
                        'raw':'{"verdict":"UNKNOWN","findings":[]}',
                        'transport_complete':True}
            with patch('cpu_schema_calibration.run_prompt',side_effect=fake) as run:
                result=execute('phi4','coverage',root)
                self.assertEqual(run.call_count,4)
                self.assertEqual(result,json.loads(root.read_text()))
                self.assertEqual(result['status'],'COMPLETE')
                self.assertEqual(len(result['rows']),4)
                verify(result)
                with self.assertRaises(FileExistsError):
                    execute('phi4','coverage',root)
                self.assertEqual(run.call_count,4)

    def test_aggregate_requires_exact_shard_set(self):
        with tempfile.TemporaryDirectory() as d:
            records=[]
            for model in ('phi4','qwen'):
                for family in ('coverage','median','allocation'):
                    with patch('cpu_schema_calibration.run_prompt',side_effect=lambda _,p,a:{
                        'prompt_sha256':hashlib.sha256(p.encode()).hexdigest(),
                        'raw':'','transport_complete':False}):
                        records.append(execute(model,family,Path(d)/f'{model}-{family}.json'))
            output=combine(records)
            self.assertEqual(output['planned'],24)
            self.assertEqual(output['transport_complete'],0)
            with self.assertRaises(ValueError):combine(records[:-1])
            with self.assertRaises(ValueError):combine(records+[records[0]])
            records[0]['rows'][0]['plan']['prompt_sha256']='bad'
            with self.assertRaises(ValueError):combine(records)

    def test_partial_aggregate_keeps_verified_prefix_and_missing_slots(self):
        from cpu_schema_calibration import collect
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'receipt.json'
            with patch('cpu_schema_calibration.run_prompt',side_effect=lambda _,p,a:{
                'prompt_sha256':hashlib.sha256(p.encode()).hexdigest(),
                'raw':'{"verdict":"UNKNOWN","findings":[]}',
                'transport_complete':True}):
                receipt=execute('phi4','coverage',root)
            receipt['status']='RUNNING'
            receipt['rows']=receipt['rows'][:2]
            data=collect([receipt])
            self.assertEqual(data['status'],'PARTIAL_SCHEDULE')
            self.assertEqual(data['planned'],24)
            self.assertEqual(len(data['rows']),2)
            self.assertEqual(len(data['unresolved']),22)
            self.assertEqual(data['transport_complete'],2)
            self.assertEqual(len(data['missing_shards']),5)
            with self.assertRaises(ValueError):
                collect([receipt,receipt])
            receipt['rows'].reverse()
            with self.assertRaises(ValueError):
                collect([receipt])
