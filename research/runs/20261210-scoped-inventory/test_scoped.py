import copy
import unittest
from scoped import project, verify

def doc(i,scope,role,rev,available=True):
    return dict(id=i,scope=scope,role=role,revision=rev,available=available)

class ScopedTests(unittest.TestCase):
    def setUp(self):
        self.rows=[doc("A1","A","rate",1),doc("A2","A","rate",2,False),
                   doc("A3","A","rate",2),doc("AU","A","usage",1),
                   doc("AN","A","notes",1),doc("BU","B","usage",1)]
        self.scopes=["A"]; self.roles=["rate","usage"]
        self.p=project(self.rows,self.scopes,self.roles)
    def check(self,p,rows=None,scopes=None,roles=None):
        return verify(self.rows if rows is None else rows,
                      self.scopes if scopes is None else scopes,
                      self.roles if roles is None else roles,p)
    def test_exact_projection(self):
        self.assertTrue(self.check(self.p))
        self.assertEqual([r["id"] for r in self.p["records"]],["A1","A2","A3","AU"])
        self.assertEqual(self.p["coverage"],"NEED_ARCHIVE")
    def test_missing_unavailable(self):
        p=copy.deepcopy(self.p);p["records"].pop(1)
        self.assertFalse(self.check(p))
    def test_missing_equal_revision(self):
        p=copy.deepcopy(self.p);p["records"].pop(2)
        self.assertFalse(self.check(p))
    def test_stale(self):
        self.assertFalse(self.check(self.p,self.rows+[doc("A4","A","rate",3)]))
    def test_wrong_scope(self):
        self.assertFalse(self.check(self.p,scopes=["B"]))
    def test_wrong_role(self):
        self.assertFalse(self.check(self.p,roles=["usage"]))
    def test_availability_change(self):
        p=copy.deepcopy(self.p);p["records"][1]["available"]=True
        self.assertFalse(self.check(p))
    def test_status_not_authoritative(self):
        p=copy.deepcopy(self.p);p["coverage"]="COVERED"
        self.assertFalse(self.check(p))
    def test_ambiguous_scope_retained(self):
        p=project(self.rows,["A","B"],self.roles)
        self.assertEqual(p["coverage"],"NEED_SCOPE")
        self.assertTrue(self.check(p,scopes=["A","B"]))
    def test_duplicate_identity_rejected(self):
        with self.assertRaises(ValueError):
            project(self.rows+[self.rows[0]],self.scopes,self.roles)
    def test_no_scope(self):
        p=project(self.rows,[],self.roles)
        self.assertEqual(p["coverage"],"NEED_SCOPE")
        self.assertTrue(self.check(p,scopes=[]))
    def test_incomplete_authority_is_undetectable_here(self):
        # A self-consistent subset of the authoritative input is not proof
        # of completeness of that input. This is a deliberate counterexample.
        incomplete=[r for r in self.rows if r["id"]!="A2"]
        p=project(incomplete,self.scopes,self.roles)
        self.assertTrue(self.check(p,incomplete))
        self.assertFalse(self.check(p))

if __name__=="__main__":unittest.main()
