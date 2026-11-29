import unittest,json
from pilot import fixtures,score,prompt
from compact import serialize,unpack
class Contract(unittest.TestCase):
    def test_pairs_and_balance(self):
        rows=fixtures()
        self.assertEqual(len(rows),12)
        self.assertEqual([sum(r['gold']==x for r in rows) for x in 'XYZ'],[4,4,4])
        for r in rows:
            self.assertEqual(unpack(json.loads(serialize(r['cards'],True))),r['cards'])
            self.assertEqual(prompt(r,False).split('Evidence:\n')[0],prompt(r,True).split('Evidence:\n')[0])
    def test_strict_answer(self):
        self.assertEqual(score(' X\n','X'),(True,True))
        self.assertEqual(score('Y','X'),(True,False))
        self.assertEqual(score('X because','X'),(False,False))
        self.assertEqual(score('','X'),(False,False))
