import unittest

from packet import build_packet, parse_findings


class PacketTests(unittest.TestCase):
    def test_same_diff_and_stable_prefix(self):
        raw = build_packet('intent', 'diff', {})
        full = build_packet('intent', 'diff', {'b.py': 'B', 'a.py': 'A'})
        self.assertTrue(full.startswith(raw))
        self.assertEqual(full, build_packet('intent', 'diff', {'a.py': 'A', 'b.py': 'B'}))
        self.assertLess(full.index('a.py'), full.index('b.py'))

    def test_only_complete_structured_findings_are_accepted(self):
        good = '{"findings":[{"path":"a.py","line":3,"issue":"wrong","trigger":"empty","expected":"run","observed":"skip"}],"uncertainties":[]}'
        self.assertEqual(parse_findings(good, 'stop')['findings'][0]['line'], 3)
        with self.assertRaises(ValueError):
            parse_findings(good, 'length')
        with self.assertRaises(ValueError):
            parse_findings('{"findings":[{"path":"a.py"}],"uncertainties":[]}', 'stop')
