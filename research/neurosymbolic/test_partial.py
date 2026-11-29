import collections
import itertools
import unittest
from partial import fixtures, evaluate
from pilot import allowed, LABELS

class PartialContract(unittest.TestCase):
    def test_balanced_partial_cases(self):
        rows=fixtures()
        self.assertEqual(len(rows),108)
        self.assertEqual(len({r["id"] for r in rows}),108)
        self.assertEqual(collections.Counter(r["gold"] for r in rows),dict.fromkeys(LABELS,36))
        self.assertEqual(collections.Counter(r["order"].index(r["gold"]) for r in rows),dict.fromkeys(range(3),36))
        groups=collections.defaultdict(list)
        for r in rows:
            self.assertEqual(len(allowed(r["certified"])),2)
            self.assertIn(r["gold"],allowed(r["certified"]))
            groups[r["case"]].append(tuple(r["order"]))
        self.assertEqual(len(groups),18)
        for orders in groups.values():
            self.assertEqual(set(orders),set(itertools.permutations(LABELS)))

    def test_paired_win_and_no_synergy(self):
        r={"gold":"DEFER","order":["DENIED","DEFER","ALLOW"],"certified":{"A":"T","B":"U"}}
        a=evaluate(r,[3,2,1])
        self.assertEqual((a["baseline"],a["hybrid"]),("DENIED","DEFER"))
        self.assertIsNone(a["symbolic"])
        b=evaluate(r,[3,1,2])
        self.assertEqual(b["hybrid"],"ALLOW")

    def test_corrupt_certification_can_exclude_truth(self):
        r={"gold":"ALLOW","order":["ALLOW","DEFER","DENIED"],"certified":{"A":"U"}}
        self.assertEqual(evaluate(r,[3,2,1])["hybrid"],"DEFER")
