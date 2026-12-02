import json
import unittest
from cpu_quality import prompt_for
from history_probe import payload
from family_calibration import full_wire, text_prompt
from producer_context import receipt_evidence, mean_wire, mean_source, mean_prompt, witnesses

class ProducerContextTests(unittest.TestCase):
    def test_receipt_contrast_only_adds_evidence(self):
        for case in ('a','b'):
            baseline=payload([{'role':'user','content':prompt_for(case,'numbered')}])
            plain=json.loads(full_wire('super',case,baseline,minimal=True,representation='numbered-text'))
            richer=json.loads(full_wire('super',case,baseline,minimal=True,representation='numbered-text',producer_evidence=True))
            self.assertEqual(plain.pop('messages'),[{'role':'user','content':text_prompt(case)}])
            self.assertEqual(richer.pop('messages'),[{'role':'user','content':text_prompt(case)+receipt_evidence()}])
            self.assertEqual(plain,richer)
    def test_weighted_pair_independent_controls(self):
        rows=witnesses()
        self.assertEqual(len(rows),8)
        self.assertEqual(sum(r['correct'] for r in rows if r['case']=='mean-old'),3)
        self.assertTrue(all(r['correct'] for r in rows if r['case']=='mean-fixed'))
        for case in ('mean-old','mean-fixed'):
            a=json.loads(mean_wire('super',case,False));b=json.loads(mean_wire('super',case,True))
            self.assertEqual(a.pop('messages'),[{'role':'user','content':mean_prompt(case,False)}])
            self.assertEqual(b.pop('messages'),[{'role':'user','content':mean_prompt(case,True)}])
            self.assertEqual(a,b)
            self.assertIn('mean',mean_source(case))
            self.assertNotIn('tools',a)
        with self.assertRaises(ValueError): mean_source('other')

    def test_compact_invariants_change_only_the_context_appendix(self):
        from producer_context import receipt_invariants
        for case in ('a','b'):
            baseline=payload([{'role':'user','content':prompt_for(case,'numbered')}])
            bare=json.loads(full_wire('super',case,baseline,minimal=True,representation='numbered-text'))
            compact=json.loads(full_wire('super',case,baseline,minimal=True,representation='numbered-text',producer_evidence='invariants'))
            self.assertEqual(compact.pop('messages'),[{'role':'user','content':text_prompt(case)+receipt_invariants()}])
            bare.pop('messages')
            self.assertEqual(bare,compact)
        self.assertLess(len(receipt_invariants()),len(receipt_evidence()))
        with self.assertRaises(ValueError):
            full_wire('super','a',payload([{'role':'user','content':prompt_for('a','numbered')}]),minimal=True,representation='numbered-text',producer_evidence='unknown')
