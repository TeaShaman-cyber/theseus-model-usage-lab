import unittest
from coverage_select import select

def d(i,scope,role,rev,available=True):
    return dict(id=i,scope=scope,role=role,revision=rev,available=available)

class CoverageTests(unittest.TestCase):
    def setUp(self):
        self.rows=[d("C1","C","rate",1),d("C2","C","rate",2),
                   d("CU","C","usage",1),d("CN","C","notes",1),
                   d("B1","B","rate",1),d("BU","B","usage",1)]
    def test_scope_and_roles(self):
        ids,status=select(self.rows,["C"],["rate","usage"])
        self.assertEqual((ids,status),(["C1","C2","CU"],"COVERED"))
    def test_missing_current_revision(self):
        self.rows[1]["available"]=False
        self.assertEqual(select(self.rows,["C"],["rate","usage"])[1],"NEED_ARCHIVE")
    def test_missing_old_revision_still_requires_coverage(self):
        self.rows[0]["available"]=False
        self.assertEqual(select(self.rows,["C"],["rate","usage"])[1],"NEED_ARCHIVE")
    def test_conflicting_candidates_preserved(self):
        self.rows.append(d("C2B","C","rate",2))
        ids,status=select(self.rows,["C"],["rate","usage"])
        self.assertIn("C2B",ids)
        self.assertEqual(status,"COVERED") # availability is not semantic agreement
    def test_ambiguity_preserved(self):
        ids,status=select(self.rows,["B","C"],["rate","usage"])
        self.assertEqual(status,"NEED_SCOPE")
        self.assertEqual(set(ids),{"B1","BU","C1","C2","CU"})
    def test_absent_required_role(self):
        self.assertEqual(select(self.rows,["D"],["rate","usage"])[1],"NEED_ARCHIVE")
    def test_unknown_scope_not_guessed(self):
        self.assertEqual(select(self.rows,[],["rate","usage"]),( [],"NEED_SCOPE"))
    def test_duplicate_identity_rejected(self):
        with self.assertRaises(ValueError): select(self.rows+[self.rows[0]],["C"],["rate"])
if __name__=="__main__":unittest.main()
