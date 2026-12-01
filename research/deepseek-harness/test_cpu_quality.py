import json
import unittest
from cpu_quality import arms, prompt_for, wire_payload, assess
from packet import source

class QualityTests(unittest.TestCase):
    def test_matched_schedule_and_context(self):
        schedule=arms()
        self.assertEqual(len(schedule),6)
        self.assertEqual(len(set(schedule)),6)
        for case in ('a','b'):
            self.assertEqual(prompt_for(case,'direct'),prompt_for(case,'native'))
            self.assertNotEqual(prompt_for(case,'native'),prompt_for(case,'numbered'))
            for arm in ('direct','native','numbered'):
                self.assertNotIn('4733683528',prompt_for(case,arm))
    def test_fixed_sampling_budget(self):
        x=json.loads(wire_payload(b'{"messages":[{"role":"user","content":"fixture"}],"max_tokens":2048}'))
        self.assertEqual((x['max_tokens'],x['seed'],x['temperature']), (768,42,0))
        self.assertTrue(x['stream'])
    def test_validation_is_not_semantic_truth(self):
        r=assess('{"verdict":"UNKNOWN","findings":[]}',source('a'),True)
        self.assertTrue(r['accepted']);self.assertEqual(r['verdict'],'UNKNOWN')
        self.assertFalse(assess('{"verdict":"CLEAN","findings":[]}',source('b'),True)['accepted'])
        self.assertFalse(assess('{"verdict":"UNKNOWN","findings":[]}',source('a'),False)['accepted'])
