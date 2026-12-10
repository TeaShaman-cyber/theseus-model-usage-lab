import unittest
from projection import latest, score

def e(seq, key, state="open", cents=10):
    return dict(seq=seq, key=key, state=state, category="tea", depot="north",
                units=2, price_cents=cents)

class ProjectionTests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(latest([]), [])
        self.assertEqual(score([]), (0, []))

    def test_replacement_retains_original_anchor(self):
        rows = [e(1,"A"),e(2,"B"),e(3,"A",cents=25)]
        self.assertEqual(latest(rows), rows[1:])
        self.assertEqual(score(latest(rows)), (70,[2,3]))

    def test_cancelled_latest_event_is_not_dropped(self):
        rows = [e(1,"A"),e(2,"A",state="cancelled")]
        self.assertEqual(latest(rows), [rows[1]])
        self.assertEqual(score(latest(rows)), (0,[]))

    def test_restore_after_cancellation(self):
        rows = [e(1,"A"),e(2,"A",state="cancelled"),e(3,"A",cents=35)]
        self.assertEqual(score(latest(rows)),(70,[3]))

    def test_incremental_reduction_matches_full_reduction(self):
        rows = [e(1,"A"),e(2,"B"),e(3,"A",state="cancelled"),e(4,"C")]
        self.assertEqual(latest(latest(rows[:2])+rows[2:]),latest(rows))

    def test_reject_out_of_order_or_duplicate_sequence(self):
        for rows in ([e(2,"A"),e(1,"B")],[e(1,"A"),e(1,"B")]):
            with self.assertRaises(ValueError):
                latest(rows)

    def test_snapshot_is_not_an_archive(self):
        a,b=[e(1,"A",cents=11),e(2,"A",cents=20)],[e(1,"A",cents=99),e(2,"A",cents=20)]
        self.assertEqual(latest(a),latest(b))
        self.assertNotEqual(score(a[:1]),score(b[:1]))

if __name__=="__main__":
    unittest.main()
