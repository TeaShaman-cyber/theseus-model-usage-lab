import unittest
from swarm import build_prompt, compact


class SwarmTests(unittest.TestCase):
    def test_prompt_scopes_one_task(self):
        task = {'path':'a.py', 'question':'Find a defect', 'code':'return 1'}
        prompt = build_prompt(task)
        self.assertIn('a.py', prompt)
        self.assertIn('return 1', prompt)
        self.assertIn('Find a defect', prompt)

    def test_compact_marks_missing_and_unverified(self):
        rows = [{'worker':'a', 'output':'candidate', 'finish':'stop'}]
        result = compact(['a', 'b'], rows)
        self.assertEqual(result['missing'], ['b'])
        self.assertEqual(result['candidates'][0]['status'], 'UNVERIFIED')
        self.assertEqual(result['candidates'][0]['output'], 'candidate')
        with self.assertRaises(ValueError):
            compact(['a'], rows + rows)
