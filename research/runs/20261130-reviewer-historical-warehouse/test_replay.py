import unittest
from replay import closure, import_edges, observed_scope

class HistoricalTests(unittest.TestCase):
    def test_scoped_imports_and_cycle(self):
        sources={'a.py':'from b import work\n', 'b.py':'import a\nimport outside\n', 'test_a.py':'import a\n', 'noise.py':'pass\n'}
        edges=import_edges(sources)
        self.assertIn(('a.py','b.py','imports'),edges)
        self.assertIn(('a.py','test_a.py','tested_by_candidate'),edges)
        self.assertEqual(closure(edges,'a.py'),{'a.py','b.py','test_a.py'})
    def test_scope_is_not_global(self):
        self.assertTrue(observed_scope(['a.py:1-10'],'a.py',10))
        self.assertFalse(observed_scope(['a.py:1-10'],'a.py',11))
        self.assertFalse(observed_scope(['a.py'],'b.py',1))
