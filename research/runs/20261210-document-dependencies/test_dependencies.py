import unittest
from dependencies import expand

class Tests(unittest.TestCase):
    def test_chain_and_cycle(self):
        docs={"A":"See document B.", "B":"See document C.", "C":"See document A.", "D":"Unrelated."}
        self.assertEqual(expand(docs,["A"]),(["A","B","C"],[]))
    def test_missing(self):
        self.assertEqual(expand({"A":"See document B.","B":None},["A"]),(["A"],["B"]))
    def test_unknown_reference(self):
        self.assertEqual(expand({"A":"See document Z."},["A"]),(["A"],["Z"]))
    def test_seed_missing(self):
        self.assertEqual(expand({"A":None},["A"]),([],["A"]))
    def test_duplicate_reference(self):
        self.assertEqual(expand({"A":"See document B. See document B.","B":"Value."},["A"]),(["A","B"],[]))
    def test_unlinked_documents_are_not_discovered(self):
        docs={"A":"Base fee 100.","B":"Binding adjustment 50."}
        self.assertEqual(expand(docs,["A"]),(["A"],[]))
    def test_empty_seed(self):
        self.assertEqual(expand({"A":"Value."},[]),([],[]))
    def test_exact_identifier(self):
        self.assertEqual(expand({"A":"See document B-2.","B-2":"Value.","B":"Other."},["A"]),(["A","B-2"],[]))
if __name__=="__main__":unittest.main()
