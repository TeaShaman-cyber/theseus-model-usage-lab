import unittest
from topology import partition, rebind, diversified
from neighborhood import expand
class Tests(unittest.TestCase):
    def setUp(self):
        self.sessions={"A":{"a1":"same","a2":"second","a3":"noise"},
                       "B":{"b1":"same","b2":"different","b3":"other"}}
    def test_partition_preserves_all_occurrences(self):
        for kind in ("original","split","rotated","singleton"):
            p=partition(self.sessions,kind)
            self.assertEqual({i:t for s in p.values() for i,t in s.items()},
                             {i:t for s in self.sessions.values() for i,t in s.items()})
            self.assertEqual(sum(map(len,p.values())),6)
    def test_split_separates_adjacent(self):
        p=partition(self.sessions,"split")
        self.assertEqual(p["A:0"],{"a1":"same","a3":"noise"})
        self.assertEqual(p["A:1"],{"a2":"second"})
    def test_rotated_preserves_sizes_and_moves_middle(self):
        p=partition(self.sessions,"rotated")
        self.assertEqual(p["A"],{"a1":"same","b2":"different","a3":"noise"})
        self.assertEqual(p["B"],{"b1":"same","a2":"second","b3":"other"})
    def test_rebind_retains_duplicates(self):
        p=partition(self.sessions,"split")
        g=rebind([{"text":"same"}],p)
        self.assertEqual({(o["session_id"],o["message_id"]) for o in g[0]["occurrences"]},{("A:0","a1"),("B:0","b1")})
        self.assertEqual(set(expand(g,p)),{"a1","a3","b1","b3"})
    def test_diversity_skips_redundant_source(self):
        g=rebind([{"text":t} for t in ("second","noise","different")],self.sessions)
        self.assertEqual([x["text"] for x in diversified(g,2)],["second","different"])
    def test_diversity_maximum_not_guaranteed(self):
        g=rebind([{"text":t} for t in ("second","noise")],self.sessions)
        self.assertEqual(len(diversified(g,3)),1)
    def test_missing_text_rejected(self):
        with self.assertRaises(ValueError):rebind([{"text":"missing"}],self.sessions)
    def test_duplicate_identity_rejected(self):
        with self.assertRaises(ValueError):partition({"A":{"x":"one"},"B":{"x":"two"}},"split")
if __name__=="__main__":unittest.main()
