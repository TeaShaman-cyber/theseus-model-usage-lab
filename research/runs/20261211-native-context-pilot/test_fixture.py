import unittest
from fixture import HEAD, BASE, records, packet, witness
class Tests(unittest.TestCase):
    def test_exact_projection(self):
        full,short=records(),packet("compact")
        self.assertEqual(short,[r for r in full if r["scope"]=="current-allocation"])
        self.assertTrue(all(r in full for r in short))
    def test_old_record_not_current(self):
        self.assertFalse(any(r["id"]=="old-1" for r in packet("compact")))
    def test_full_archive(self):
        self.assertEqual(packet("full"),records())
    def test_invalid_arm(self):
        with self.assertRaises(ValueError):packet("other")
    def test_independent_witness(self):
        self.assertEqual(witness(),{"base":88,"head":104,"expected":88,"no_guests":88})
    def test_only_target_changed(self):
        self.assertEqual([p for p in BASE if BASE[p]!=HEAD[p]],["allocation.py"])
if __name__=="__main__":unittest.main()
