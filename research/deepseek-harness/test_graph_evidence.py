import shutil
import tempfile
import unittest
from pathlib import Path

from evidence_workspace import DUCKDB
from graph_evidence import (fixture_graph, materialize, retrieve, assess, oracle,
                            SEED, REQUIRED, COUNTER)


class GraphTests(unittest.TestCase):
    def test_ast_edges_and_witness(self):
        graph = fixture_graph()
        edges = {(e[0], e[1], e[2]) for e in graph.edges}
        self.assertIn((SEED, 'checks.check', 'calls'), edges)
        self.assertIn(('checks.check', 'checks.numeric', 'calls'), edges)
        self.assertEqual(graph.nodes[COUNTER]['status'], 'FAIL')
        self.assertEqual(graph.nodes['qa.ordinary']['status'], 'PASS')
        self.assertIn('external:isinstance', graph.nodes)

    def test_independent_coverage_guard(self):
        graph = fixture_graph()
        rows = [graph.nodes[k] for k in sorted(REQUIRED)]
        self.assertTrue(assess(rows, len(rows))['coverage_complete'])
        self.assertEqual(assess(rows, len(rows))['counterevidence'], [COUNTER])
        partial = [r for r in rows if r['id'] != COUNTER]
        self.assertFalse(assess(partial, len(rows))['coverage_complete'])
        self.assertEqual(assess(partial, len(rows))['missing'], [COUNTER])

    @unittest.skipUnless(shutil.which(DUCKDB), 'governed DuckDB CLI absent')
    def test_sql_closure_cycle_scope_cutoff_and_lexical_miss(self):
        graph = fixture_graph()
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / 'graph.db'
            materialize(db, graph)
            before = db.read_bytes()
            rows, total = retrieve(db, graph.revision, SEED)
            ids = {r['id'] for r in rows}
            self.assertEqual(ids, oracle(graph, SEED))
            self.assertEqual(total, len(ids))
            self.assertTrue(REQUIRED <= ids)
            self.assertNotIn('qa.stale', ids)
            self.assertNotIn('qa.noise', ids)
            self.assertIn('external:isinstance', ids)
            self.assertEqual(assess(rows,total)['counterevidence'], [COUNTER])
            limited, count = retrieve(db, graph.revision, SEED, limit=1)
            self.assertGreater(count, len(limited))
            self.assertFalse(assess(limited,count)['coverage_complete'])
            lexical = [r for r in graph.nodes.values() if r['revision']==graph.revision and 'seconds' in r['text']]
            self.assertNotIn(COUNTER, {r['id'] for r in lexical})
            self.assertEqual(db.read_bytes(), before)

    @unittest.skipUnless(shutil.which(DUCKDB), 'governed DuckDB CLI absent')
    def test_missing_edge_is_not_complete_even_when_oracle_agrees(self):
        graph = fixture_graph()
        graph.edges = [e for e in graph.edges if e[1] != COUNTER]
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / 'graph.db'
            materialize(db, graph)
            rows, total = retrieve(db, graph.revision, SEED)
            self.assertEqual({r['id'] for r in rows}, oracle(graph, SEED))
            self.assertEqual(assess(rows, total)['missing'], [COUNTER])
            self.assertFalse(assess(rows, total)['coverage_complete'])
            rows, total = retrieve(db, 'unknown-revision', SEED)
            self.assertEqual((rows, total), ([], 0))
            self.assertFalse(assess(rows, total)['coverage_complete'])

    def test_graph_adapter_is_fixed_to_changed_symbol(self):
        from graph_stdio import graph_query
        for name,args in (('sql', {'query':'SELECT 1'}), ('impact', {'symbol':'external:isinstance','limit':32}),
                          ('impact', {'symbol':SEED,'limit':True}), ('impact', {'symbol':SEED,'limit':32,'path':'x'})):
            with self.assertRaises(ValueError):
                graph_query(None, name, args)
