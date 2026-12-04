import unittest
from corpus import cases, packet, witness


class CorpusTest(unittest.TestCase):
    def test_two_families_each_with_matching_control(self):
        rows = cases()
        self.assertEqual(len(rows), 4)
        for family in ('mean', 'columns'):
            pair = [r for r in rows if r['family'] == family]
            self.assertEqual(len(pair), 2)
            self.assertEqual({witness(r)['matches'] for r in pair}, {True, False})

    def test_function_only_is_identical_but_shapes_distinguish(self):
        for family in ('mean', 'columns'):
            a,b = [r for r in cases() if r['family'] == family]
            self.assertEqual(packet(a,'I'), packet(b,'I'))
            self.assertNotEqual(packet(a,'J'), packet(b,'J'))
            for row in (a,b):
                self.assertTrue(packet(row,'J').startswith(packet(row,'I')))

    def test_no_evaluator_label_or_witness_in_prompt(self):
        for row in cases():
            for arm in ('I','J'):
                prompt=packet(row,arm)
                self.assertNotIn(row['id'], prompt)
                self.assertNotIn('expected=',prompt)
                self.assertNotIn('matches=',prompt)
                self.assertNotIn('fixture-private',prompt)

    def test_invalid_arm_rejected(self):
        with self.assertRaises(ValueError):
            packet(cases()[0],'unknown')
