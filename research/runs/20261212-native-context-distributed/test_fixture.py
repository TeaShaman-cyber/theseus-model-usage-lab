import unittest
from fixture import BASE,HEAD,packet,witness

class Tests(unittest.TestCase):
    def test_only_schedule_changes(self):
        self.assertEqual([k for k in HEAD if HEAD[k]!=BASE[k]],["schedule.py"])
    def test_independent_expected_results(self):
        self.assertEqual(witness(),{
            "base":[85,6],"head":[90,5],"expected":[85,6],
            "zero_base":[0,0],"zero_head":[0,0],
            "one_base":[25,2],"one_head":[30,2]})
    def test_compact_is_exact_subset(self):
        self.assertEqual(packet("compact"),[r for r in packet("full") if r["scope"]=="current-schedule"])
    def test_no_archive(self):
        self.assertEqual(packet("none"),[])
    def test_retired_rules_removed(self):
        self.assertEqual(sum(r["scope"]=="retired" for r in packet("full")),2)
        self.assertEqual(sum(r["scope"]=="retired" for r in packet("compact")),0)
    def test_invalid_arm(self):
        with self.assertRaises(ValueError):packet("invalid")
if __name__=="__main__":unittest.main()
