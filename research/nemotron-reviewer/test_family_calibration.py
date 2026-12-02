import json
import unittest
from family_calibration import wire, PROFILES, estimate
from synthetic_receipt_review import prompt

class FamilyCalibrationTests(unittest.TestCase):
    def test_fixed_source_and_documented_model_controls(self):
        expected={'lightning':32768,'ultra':32768,'super':131072,'bolt':65536}
        for model,cap in expected.items():
            body=json.loads(wire(model,'receipt-old'))
            self.assertEqual(body['max_tokens'],cap)
            self.assertEqual(body['model'],PROFILES[model]['model'])
            self.assertEqual(body['messages'],[{'role':'user','content':prompt('receipt-old')}])
            self.assertNotIn('tools',body)
            self.assertNotIn('thinking_token_budget',body)
            self.assertNotIn('response_format',body)
        self.assertEqual(json.loads(wire('lightning','receipt-fixed'))['reasoning_budget'],-1)
        self.assertEqual(json.loads(wire('super','receipt-fixed'))['reasoning_effort'],'high')
        self.assertFalse(json.loads(wire('bolt','receipt-fixed'))['skip_special_tokens'])
        with self.assertRaises((KeyError,ValueError)): wire('unknown','receipt-old')
        with self.assertRaises(ValueError): wire('bolt','unknown')
    def test_cost_accounting_keeps_cached_tokens_separate(self):
        self.assertAlmostEqual(estimate(1000000,900000,100000),0.0419)
        self.assertAlmostEqual(estimate(1000000,0,100000),0.1274)
        with self.assertRaises(ValueError): estimate(100,101,20)
