import unittest

from transfer import select, nonstdlib


class SelectionTest(unittest.TestCase):
    def test_union_is_bounded_deduplicated_and_order_independent(self):
        rows = [
            {"path": p, "symbol": s, "filename": f, "fields": k, "imports": i}
            for p, s, f, k, i in [
                ("a", 1, 0, 0, 0), ("b", 1, 0, 1, 0), ("c", 1, 0, 2, 0),
                ("d", 0, 0, 2, 0), ("e", 0, 1, 0, 0), ("f", 0, 0, 0, 1),
                ("z", 0, 0, 0, 0)
            ]
        ]
        expected = {"symbol": ["a", "b"], "filename": ["e"],
                    "fields": ["c", "d"], "imports": ["f"]}
        self.assertEqual(select(rows), expected)
        self.assertEqual(select(list(reversed(rows))), expected)

    def test_zero_overlap_produces_no_candidates(self):
        self.assertEqual(select([]), {k: [] for k in ("symbol", "filename", "fields", "imports")})

    def test_shared_stdlib_import_not_a_specific_contract(self):
        self.assertEqual(nonstdlib({"pathlib.Path", "json.loads", "crapper.languages.functions_in_file"}),
                         {"crapper.languages.functions_in_file"})
