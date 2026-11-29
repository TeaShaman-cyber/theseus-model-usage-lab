import unittest
from receipt import validate

class ReceiptTests(unittest.TestCase):
    def fixture(self):
        return {'prompts': [{'support':[1,2], 'selected':[1,2,3], 'coordinates':[0.1,0.2], 'projection_error':1e-7, 'repeat_equal':True, 'relative_error':0.8} for _ in range(4)], 'peak_rss_kib':1234}
    def test_valid(self):
        validate(self.fixture())
    def test_reject_missing_trial(self):
        x=self.fixture(); x['prompts'].pop()
        with self.assertRaises(ValueError): validate(x)
    def test_reject_nonfinite(self):
        x=self.fixture(); x['prompts'][0]['relative_error']=float('nan')
        with self.assertRaises(ValueError): validate(x)
    def test_reject_projection_mismatch(self):
        x=self.fixture(); x['prompts'][0]['projection_error']=0.01
        with self.assertRaises(ValueError): validate(x)
    def test_reject_repeat_mismatch(self):
        x=self.fixture(); x['prompts'][0]['repeat_equal']=False
        with self.assertRaises(ValueError): validate(x)
    def test_reject_malformed_support(self):
        x=self.fixture(); x['prompts'][0]['support']=[1,1]
        with self.assertRaises(ValueError): validate(x)
