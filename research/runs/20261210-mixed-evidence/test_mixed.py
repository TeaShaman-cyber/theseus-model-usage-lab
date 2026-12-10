import unittest
from mixed import select, oracle

def row(n,key,state="open",price=10):
    return dict(seq=n,key=key,state=state,category="tea",depot="north",units=2,price_cents=price)

class MixedTests(unittest.TestCase):
    def setUp(self):
        self.rows=[row(1,"A"),row(2,"B"),row(3,"A","cancelled"),
                   row(4,"A",price=30)]
    def test_latest_includes_reinstatement(self):
        self.assertEqual(select(self.rows,("state",4)),self.rows[1:2]+self.rows[3:])
    def test_as_of_excludes_future(self):
        self.assertEqual(select(self.rows,("state",3)),self.rows[1:3])
        self.assertEqual(oracle(self.rows,("state",3)),(20,[2]))
    def test_history_includes_cancelled_version(self):
        self.assertEqual(select(self.rows,("cancellations",4,"A")),self.rows[0:1]+self.rows[2:])
        self.assertEqual(oracle(self.rows,("cancellations",4,"A")),(1,[3]))
    def test_history_not_recoverable_from_latest(self):
        self.assertNotEqual(oracle(self.rows,("cancellations",4,"A")),
                            oracle(select(self.rows,("state",4)),("cancellations",4,"A")))
    def test_unknown_query_rejected(self):
        with self.assertRaises(ValueError):
            select(self.rows,("unknown",4))
    def test_future_checkpoint_rejected(self):
        with self.assertRaises(ValueError):
            select(self.rows,("state",5))
    def test_no_matching_key(self):
        self.assertEqual(select(self.rows,("cancellations",4,"C")),[])
    def test_invalid_archive_order(self):
        with self.assertRaises(ValueError):
            select([self.rows[1],self.rows[0]],("state",2))
if __name__=="__main__":
    unittest.main()
