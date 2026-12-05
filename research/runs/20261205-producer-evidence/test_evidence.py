import unittest
from evidence import project

class EvidenceProjectionTest(unittest.TestCase):
    def test_selects_all_tracked_literal_paths_not_gold(self):
        tree={"a/x.py":"100644 blob","a/y.py":"100755 blob","a/sub":"040000 tree","a/sub/z.py":"100644 blob","tools/dev/check":"100755 blob"}
        files=[{"path":"a/x.py","error":None},{"path":"a/sub/z.py","error":"missing grammar"}]
        observed=project("a/x.py a/sub/ tools/dev/check a/missing.py",tree,files,"a/x.py",{"map/detail.md":"a/sub/z.py\n"})
        self.assertEqual([x["literal"] for x in observed],["a/sub/","a/x.py","tools/dev/check"])
        self.assertEqual(observed[0],{"literal":"a/sub/","git_type":"040000 tree","map_rows":1,"parsed_rows":0,"root_literal":False,"detail_pages":["map/detail.md"]})
        self.assertEqual(observed[1]["parsed_rows"],1)
        self.assertTrue(observed[1]["root_literal"])
        self.assertEqual(observed[2]["git_type"],"100755 blob")
        self.assertEqual(observed[2]["map_rows"],0)

    def test_exact_file_membership_not_prefix(self):
        rows=project("a/x.py",{"a/x.py":"100644 blob"},[{"path":"a/x.py.bak","error":None}],"a/x.py.bak",{})
        self.assertEqual(rows[0]["map_rows"],0)
        self.assertTrue(rows[0]["root_literal"]) # raw substring, not parsed membership

    def test_directory_boundary(self):
        rows=project("a/b",{"a/b":"040000 tree"},[{"path":"a/bc/z.py","error":None},{"path":"a/b/z.py","error":None}],"",{})
        self.assertEqual(rows[0]["map_rows"],1)

if __name__=="__main__":unittest.main()
