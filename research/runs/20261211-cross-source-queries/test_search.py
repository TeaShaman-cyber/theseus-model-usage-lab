import unittest
from search import build,rank,union,score

class TestSearch(unittest.TestCase):
    def setUp(self):
        self.db=build([dict(id="A",text="maple rent rate"),
                       dict(id="B",text="maple attendance hours"),
                       dict(id="C",text="birch rent rate")])
    def tearDown(self):
        self.db.close()
    def test_exact_terms(self):
        self.assertIn("A",rank(self.db,"maple rent",3))
    def test_no_match(self):
        self.assertEqual(rank(self.db,"unicorn",4),[])
    def test_empty(self):
        self.assertEqual(rank(self.db,"",4),[])
    def test_unique_and_bounded(self):
        self.assertEqual(union([["A","B"],["A","C"]],3),["A","B","C"])
    def test_missing_not_complete(self):
        self.assertFalse(score(["A"],["A","B"])["complete"])
    def test_empty_gold_not_positive(self):
        self.assertFalse(score(["A"],[])["complete"])
    def test_duplicate_identity_rejected(self):
        with self.assertRaises(ValueError):
            build([dict(id="A",text="one"),dict(id="A",text="two")])
    def test_invalid_budget(self):
        with self.assertRaises(ValueError): rank(self.db,"maple",-1)
if __name__=="__main__":unittest.main()
