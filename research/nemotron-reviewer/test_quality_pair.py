import json
import unittest
from quality_pair import plan, witness_controls, evaluate
from packet import source

class QualityPairTests(unittest.TestCase):
    def test_existing_numbered_prompts_unchanged(self):
        rows=plan()
        self.assertEqual([r['case'] for r in rows],['a','b'])
        self.assertEqual([r['prompt_sha256'] for r in rows],['cf8e6e879d6f3dbb1d1b8c2c322b972f47f1ebb01249b9cedc57cc067a1a2bfb','d34d030d4bafe234766a44fffd0cf60390b6e94f29a162587ced15106a7afffe'])
    def test_independent_witness(self):
        rows=witness_controls()
        self.assertEqual([r['accepted'] for r in rows],[True,True,True,True,True,True,False,False])
    def test_structural_acceptance_distinct_from_target_detection(self):
        raw=json.dumps({'verdict':'UNKNOWN','findings':[]})
        self.assertTrue(evaluate('a',raw,True)['accepted'])
        self.assertFalse(evaluate('a',raw,True)['target_anchor_present'])
        self.assertFalse(evaluate('a',raw,False)['accepted'])
        line=59
        self.assertIn('math.isfinite',source('a').splitlines()[line-1])
        raw=json.dumps({'verdict':'BUG','findings':[{'line':line,'quote':source('a').splitlines()[line-1].strip(),'trigger':'seconds=true','expected':'reject Boolean','observed':'accept'}]})
        self.assertTrue(evaluate('a',raw,True)['target_anchor_present'])
