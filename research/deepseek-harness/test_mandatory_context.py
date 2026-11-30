import json
import unittest
from mandatory_context import load_context, request_prompt, require_context, accept_review


class MandatoryContextTests(unittest.TestCase):
    def setUp(self):
        self.context = load_context()
        self.prompt = request_prompt(self.context)

    def test_exact_context_must_reach_model(self):
        require_context([{'role':'user','content':self.prompt}], self.prompt)
        for content in ('Review complete', self.prompt[:-1]):
            with self.assertRaises(ValueError):
                require_context([{'role':'user','content':content}], self.prompt)
        with self.assertRaises(ValueError):
            require_context([{'role':'assistant','content':self.prompt}], self.prompt)

    def test_missing_coverage_cannot_be_clean(self):
        with self.assertRaises(ValueError):
            accept_review('{"verdict":"CLEAN","findings":[]}', self.context, delivered=True)
        self.assertEqual(accept_review('{"verdict":"UNKNOWN","findings":[]}', self.context, delivered=True)['verdict'], 'UNKNOWN')

    def test_finding_requires_evidence_and_anchor(self):
        finding={'line':31,'quote':self.context['segments'][0]['text'].splitlines()[30].strip(),'trigger':'fractional count','expected':'reject','observed':'accepted'}
        raw=json.dumps({'verdict':'BUG','findings':[finding]})
        self.assertEqual(accept_review(raw,self.context,delivered=True)['verdict'],'BUG')
        with self.assertRaises(ValueError):
            accept_review(raw,self.context,delivered=False)
        finding['quote']='invented'
        with self.assertRaises(ValueError):
            accept_review(json.dumps({'verdict':'BUG','findings':[finding]}),self.context,delivered=True)
