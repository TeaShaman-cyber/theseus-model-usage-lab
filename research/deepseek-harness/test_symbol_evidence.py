import unittest
from symbol_evidence import index, select, sql_select

class SymbolTests(unittest.TestCase):
    def test_scoped_calls_and_reverse_test_links(self):
        sources = {'a.py':'from b import work as w\ndef run():\n    return w()\ndef noise():\n    return 0\n', 'b.py':'def work():\n    return 1\n', 'test_a.py':'from a import run\nclass Test:\n    def test_run(self):\n        assert run()==1\n    def test_other(self):\n        pass\n'}
        nodes, edges, unknown = index(sources)
        reached = select(edges, ['a.py:run'])
        self.assertEqual(reached, {'a.py:run','b.py:work','test_a.py:Test.test_run'})
        self.assertEqual(set(sql_select(edges,['a.py:run'])), reached)
        self.assertFalse(unknown)
    def test_dynamic_and_shadowed_calls_not_resolved(self):
        sources = {'a.py':'def f():\n    pass\ndef run(f, obj):\n    f()\n    obj.f()\n'}
        _, edges, unknown = index(sources)
        self.assertEqual(select(edges,['a.py:run']), {'a.py:run'})
        self.assertEqual({r[2] for r in unknown}, {'f','obj.f'})
    def test_test_links_do_not_expand_into_other_production_targets(self):
        edges=[('a','test','tested_by_candidate'),('test','b','calls'),('b','c','calls')]
        self.assertEqual(select(edges,['a']),{'a','test'})
        self.assertEqual(set(sql_select(edges,['a'])),{'a','test'})

    def test_packet_preserves_source_coordinates_and_reports_gaps(self):
        from symbol_evidence import packet
        sources={'a.py':'from b import work\nLIMIT=2\ndef run():\n    return work(LIMIT)\n','b.py':'def work(n):\n    return abs(n)\n'}
        result=packet(sources,'a.py',['a.py:run'],'a'*40)
        self.assertEqual(result['revision'],'a'*40)
        self.assertEqual(result['completeness'],'UNKNOWN')
        self.assertEqual(result['segments'][0]['text'],sources['a.py'])
        self.assertEqual(result['segments'][0]['start'],1)
        self.assertIn(['b.py:work',2,'abs'],result['unresolved'])
        self.assertEqual(result['symbols'],['a.py:run','b.py:work'])

    def test_multiple_seeds_and_duplicate_edges(self):
        edges=[('a','b','calls'),('b','a','calls'),('a','b','calls')]
        self.assertEqual(sql_select(edges,['a','c','a']),['a','b','c'])
        self.assertEqual(sql_select([],['a','b']),['a','b'])
