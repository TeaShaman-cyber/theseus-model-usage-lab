import json
import unittest
from openrca_comprehension import roster, benchmark_wire, benchmark_score
from openrca_fixture.cpu_comprehension import fixtures, requests

class OpenRCAComprehensionTests(unittest.TestCase):
    def test_exact_frozen_requests_with_model_specific_settings(self):
        rows=roster()
        original=requests(fixtures())
        self.assertEqual(len(rows),12)
        self.assertEqual(len({r['case'] for r in rows}),12)
        for row,req in zip(rows,original,strict=True):
            body=json.loads(benchmark_wire('super',row['case']))
            self.assertEqual(body.pop('messages'),req['messages'])
            self.assertEqual(row['request_sha256'],req['request_sha256'])
            self.assertEqual(body['max_tokens'],131072)
            self.assertNotIn('thinking_token_budget',body)
            self.assertNotIn('tools',body)
            self.assertEqual(body['reasoning_effort'],'high')
            self.assertEqual(body['response_format'],{'type':'json_object'})
        with self.assertRaises(ValueError): benchmark_wire('super','unregistered')
    def test_frozen_gold_and_strict_scorer(self):
        gold={c['id']:c['gold'] for c in fixtures()}
        for row in roster():
            self.assertTrue(benchmark_score(row['case'],json.dumps(gold[row['id']]))['exact'])
            self.assertEqual(benchmark_score(row['case'],'{}')['status'],'REJECTED')
        self.assertEqual(benchmark_score(roster()[0]['case'],'{"q1":17.5,"q2":103.75,"q3":"api-a2","q4":null,"q4":null}')['status'],'REJECTED')
