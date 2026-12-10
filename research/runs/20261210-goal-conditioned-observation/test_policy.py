import unittest
from policy import STATES, table, acquire, choose, fit

COST=(3,1,5,8)
class PolicyTests(unittest.TestCase):
    def test_all_orders_answer_exactly(self):
        for state in STATES:
            for goal in ("fee","units","chargeable"):
                expected = (state[2]*state[3] if state[0] and not state[1] else 0) if goal=="fee" else state[2] if goal=="units" else int(state[0] and not state[1])
                for order in ((0,1,2,3),(3,2,1,0),(1,0,2,3)):
                    self.assertEqual(acquire(table(goal),state,order,COST)["answer"],expected)
    def test_goal_changes_sufficiency(self):
        state=(0,0,2,3)
        self.assertEqual(acquire(table("fee"),state,(0,1,2,3),COST)["observed"],[0])
        self.assertEqual(acquire(table("units"),state,(2,0,1,3),COST)["observed"],[2])
    def test_incomplete_table_cannot_claim_uniformity(self):
        self.assertIsNone(acquire(table("fee")[:12],STATES[0],(0,1,2,3),COST)["answer"])
    def test_unknown_target_cannot_be_ignored(self):
        rows=list(table("fee"))
        i,t,s=rows[0];rows[0]=(i,None,s)
        self.assertIsNone(acquire(tuple(rows),s,(0,1,2,3),COST)["answer"])
    def test_unavailable_document_is_not_negative_evidence(self):
        state=(1,0,2,3)
        r=acquire(table("fee"),state,(0,1,2,3),COST,missing=(3,))
        self.assertIsNone(r["answer"]); self.assertIn(3,r["attempted"])
        self.assertNotIn(3,r["observed"])
    def test_missing_irrelevant_document_does_not_prevent_answer(self):
        self.assertEqual(acquire(table("fee"),(0,0,2,3),(0,1,2,3),COST,missing=(3,))["answer"],0)
    def test_scope_and_cost_change_invalidate_lesson(self):
        rule=fit("fee",[(1,1,2,3)]*4,COST,"v1")
        self.assertEqual(choose(rule,"fee",COST,"v1")[1],"CANDIDATE")
        self.assertEqual(choose(rule,"fee",COST,"v2")[1],"UNKNOWN")
        self.assertEqual(choose(rule,"fee",(1,3,5,8),"v1")[1],"UNKNOWN")
        self.assertEqual(choose(rule,"units",COST,"v1")[1],"UNKNOWN")
    def test_invalid_order_rejected(self):
        with self.assertRaises(ValueError):
            acquire(table("fee"),STATES[0],(0,0,2,3),COST)
if __name__=="__main__":
    unittest.main()
