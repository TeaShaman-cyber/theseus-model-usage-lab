import json
import unittest
from anchor_evidence import locate_quote, numbered_prompt


class AnchorEvidenceTests(unittest.TestCase):
    def test_exact_unique_ambiguous_and_missing_are_distinct(self):
        lines = ['one', '    repeated()', 'unique()', '    repeated()']
        self.assertEqual(locate_quote(lines, 3, 'unique()'), {'status':'EXACT','candidates':[3]})
        self.assertEqual(locate_quote(lines, 2, 'unique()'), {'status':'RELOCATABLE','candidates':[3]})
        self.assertEqual(locate_quote(lines, 1, 'repeated()'), {'status':'AMBIGUOUS','candidates':[2,4]})
        self.assertEqual(locate_quote(lines, 1, 'absent'), {'status':'MISSING','candidates':[]})

    def test_numbered_target_view_preserves_other_evidence_and_original(self):
        source = {'target':'a.py','segments':[{'path':'a.py','start':1,'end':3,'text':'one\n\n  three\n'}, {'path':'b.py','start':5,'end':5,'text':'helper\n'}]}
        before = json.dumps(source, sort_keys=True)
        prompt = numbered_prompt(source, 'Review.\n')
        view = json.loads(prompt.split('\n',2)[2])
        self.assertEqual(view['segments'][0]['numbered_text'],'0001 | one\n0002 | \n0003 |   three\n')
        self.assertNotIn('text',view['segments'][0])
        self.assertEqual(view['segments'][1],source['segments'][1])
        self.assertEqual(json.dumps(source,sort_keys=True),before)

    def test_rejects_nonwhole_target(self):
        with self.assertRaises(ValueError):
            numbered_prompt({'target':'a.py','segments':[{'path':'a.py','start':2,'end':2,'text':'one'}]},'Review.\n')
