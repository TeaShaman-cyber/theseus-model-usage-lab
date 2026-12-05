import itertools, unittest
from relation import compare, python_obligation

class RelationTest(unittest.TestCase):
    def test_partition_exhaustive(self):
        universe={"a","b","c"}
        subsets=[set(t) for i in range(4) for t in itertools.combinations(sorted(universe),i)]
        for p,c,e,u in itertools.product(subsets,repeat=4):
            if not (e|u)<=p or e&u:continue
            r=compare(p,c,e,u)
            parts=[set(r[k]) for k in ("matched","missing","excluded","unknown")]
            self.assertEqual(set.union(*parts),p)
            self.assertEqual(sum(map(len,parts)),len(p))
            self.assertEqual(set(r["unexpected"]),c-p)
            self.assertEqual(set(r["missing"]),p-c-e-u)
    def test_equal_counts_not_equal_identity(self):
        r=compare({"a","b"},{"a","c"},set(),set())
        self.assertEqual(r["missing"],["b"])
        self.assertEqual(r["unexpected"],["c"])
    def test_conflicting_exclusion_rejected(self):
        with self.assertRaises(ValueError):compare({"a"},set(),{"a"},{"a"})
    def test_no_function_and_unparseable_are_distinct(self):
        self.assertEqual(python_obligation(b"x=1"),("excluded",0))
        self.assertEqual(python_obligation(b"def f(: pass"),("unknown",None))
        self.assertEqual(python_obligation(b"async def f(): pass"),("candidate",1))
    def test_excluded_produced_is_visible(self):
        r=compare({"a"},{"a"},{"a"},set())
        self.assertEqual(r["excluded_but_present"],["a"])
if __name__=="__main__":unittest.main()
