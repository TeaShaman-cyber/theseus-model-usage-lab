import unittest
from model import classify, sql_rows, oracle_rows

class ModelTests(unittest.TestCase):
    def test_slow_but_healthy(self):
        self.assertEqual(classify('current',1,46,2,'done'),'IDLE_TIMEOUT')
        self.assertEqual(classify('candidate',1,46,2,'done'),'COMPLETE')
    def test_header_idle_total_distinct(self):
        self.assertEqual(classify('candidate',301,1,1,'done'),'HEADER_TIMEOUT')
        self.assertEqual(classify('candidate',1,301,1,'done'),'IDLE_TIMEOUT')
        self.assertEqual(classify('candidate',1,200,4,'done'),'TOTAL_TIMEOUT')
    def test_no_false_completion(self):
        for p in ('current','candidate'):
            for end in ('eof','malformed','reset'):
                self.assertNotEqual(classify(p,1,1,1,end),'COMPLETE')
    def test_eof_does_not_check_current_deadline(self):
        self.assertEqual(classify('current',1,44,14,'eof'),'INCOMPLETE')
        self.assertEqual(classify('candidate',1,44,14,'eof'),'TOTAL_TIMEOUT')
    def test_independent_sql(self):
        self.assertEqual(sql_rows(),oracle_rows())
