import unittest
from transport_replay import variants, evaluate

FIXTURE=b'data: {"choices":[]}\n\ndata: [DONE]\n'

class ReplayTests(unittest.TestCase):
    def test_faults_preserve_known_prefix(self):
        rows=variants(FIXTURE)
        self.assertEqual(rows['normal'],FIXTURE)
        self.assertEqual(rows['delayed'],FIXTURE)
        self.assertEqual(rows['disconnect'],FIXTURE)
        self.assertEqual(rows['missing_done'],b'data: {"choices":[]}\n\n')
        self.assertTrue(FIXTURE.startswith(rows['partial_json']))
        self.assertTrue(rows['partial_json'].startswith(b'data: {'))
        self.assertFalse(rows['partial_json'].endswith(b'\n'))

    def test_incomplete_cannot_be_success(self):
        result={'exact':True,'done':False,'saved':False,'delivery':'FAILED','native_exit':1,'native_terminal':'error','request_count':1,'http':200,'native_exact':False}
        self.assertTrue(evaluate('missing_done',result))
        self.assertFalse(evaluate('normal',result))
        self.assertFalse(evaluate('missing_done',dict(result,saved=True)))
        self.assertFalse(evaluate('missing_done',dict(result,exact=False)))
