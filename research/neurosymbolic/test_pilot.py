import itertools
import unittest
from pilot import allowed, select, fixtures, LABELS

class Contract(unittest.TestCase):
    def test_all_full_states(self):
        for a,b,c in itertools.product("TFU",repeat=3):
            expected="DENIED" if a=="F" or b==c=="F" else "ALLOW" if a=="T" and "T" in (b,c) else "DEFER"
            self.assertEqual(allowed(dict(zip("ABC",(a,b,c)))),{expected})

    def test_partial_certification(self):
        self.assertEqual(allowed({}),set(LABELS))
        self.assertEqual(allowed({"A":"F"}),{"DENIED"})
        self.assertEqual(allowed({"A":"U","B":"T"}),{"DEFER"})
        self.assertEqual(allowed({"A":"T","B":"U"}),{"ALLOW","DEFER"})

    def test_choice_order_and_mask(self):
        self.assertEqual(select([3,2,1],["ALLOW","DEFER","DENIED"],{"DEFER","DENIED"}),"DEFER")
        self.assertEqual(select([3,2,1],["DENIED","ALLOW","DEFER"],{"ALLOW"}),"ALLOW")
        for scores in ([float("nan"),2,1],[float("inf"),2,1],[1,2]):
            with self.assertRaises(ValueError):
                select(scores,list(LABELS),set(LABELS))

    def test_fixture_integrity(self):
        rows=fixtures()
        self.assertEqual(len(rows),27)
        self.assertEqual(len({r["id"] for r in rows}),27)
        for row in rows:
            self.assertIn(row["gold"],allowed(row["certified"]))
            self.assertEqual(set(row["order"]),set(LABELS))
            self.assertNotIn("gold",row["prompt"])
        self.assertTrue(any(len(allowed(r["certified"]))==1 for r in rows))
        self.assertTrue(any(len(allowed(r["certified"]))==3 for r in rows))
