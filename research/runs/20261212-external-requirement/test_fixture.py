import unittest
from fixture import HEAD,BASE,packet,witness
class Tests(unittest.TestCase):
    def test_witness(self):
        self.assertEqual(witness(),dict(base=[35,20],head=[45,15],current=[35,15],retired=[45,20]))
    def test_only_allocation_changed(self):
        self.assertEqual([k for k in HEAD if HEAD[k]!=BASE[k]],["supplies.py"])
    def test_empty(self):
        self.assertEqual(packet("none"),[])
    def test_current(self):
        self.assertEqual(packet("current")[0]["status"],"ACTIVE")
    def test_retired(self):
        self.assertEqual(packet("retired")[0]["status"],"RETIRED")
    def test_unknown(self):
        with self.assertRaises(ValueError):packet("other")
if __name__=="__main__":unittest.main()
