import json
import unittest

from numerical_pairs import CASES, packet, prompt, wire
from numerical_gold import GOLD, witnesses


class NumericalPairTests(unittest.TestCase):
    def test_six_cases_and_balanced_pairing(self):
        self.assertEqual(len(CASES), 6)
        self.assertEqual(set(CASES), set(GOLD))
        self.assertEqual(sum(row['positive'] for row in GOLD.values()), 3)
        for family in ('coverage', 'median', 'allocation'):
            self.assertEqual(sum(GOLD[c]['positive'] for c in CASES if c.startswith(family)), 1)

    def test_independent_witnesses(self):
        rows = witnesses()
        self.assertEqual(len(rows), 30)
        for case in CASES:
            cases = [row for row in rows if row['case'] == case]
            self.assertEqual(len(cases), 5)
            self.assertEqual(any(not row['correct'] for row in cases), GOLD[case]['positive'])
            self.assertTrue(any(row['correct'] for row in cases))

    def test_representations_change_only_rendering(self):
        for case in CASES:
            source = packet(case)
            for model in ('super', 'lightning'):
                a = json.loads(wire(model, case, 'numbered-json'))
                b = json.loads(wire(model, case, 'numbered-text'))
                self.assertEqual(a.pop('messages'), [{'role': 'user', 'content': prompt(case, 'numbered-json')}])
                self.assertEqual(b.pop('messages'), [{'role': 'user', 'content': prompt(case, 'numbered-text')}])
                self.assertEqual(a, b)
                self.assertNotIn('tools', a)
                self.assertEqual(a['response_format'], {'type': 'json_object'})
            numbered = json.loads(prompt(case, 'numbered-json').rstrip().rsplit('\n', 1)[1])['segments'][0]['numbered_text']
            self.assertEqual(''.join(line.split(' | ', 1)[1] for line in numbered.splitlines(keepends=True)), source['segments'][0]['text'])
            self.assertTrue(prompt(case, 'numbered-text').endswith(numbered))
            self.assertNotIn(case, prompt(case, 'numbered-text'))

    def test_unknown_cases_rejected(self):
        with self.assertRaises(ValueError):
            packet('unregistered')
        with self.assertRaises(ValueError):
            prompt(CASES[0], 'summary')

    def test_frozen_manifest_matches_source_and_gold(self):
        import hashlib
        from pathlib import Path
        manifest = Path(__file__).resolve().parents[1] / 'runs/20261202-numerical-review-corpus/manifest.json'
        saved = json.loads(manifest.read_text())
        self.assertEqual(saved['cases'], list(CASES))
        self.assertEqual(saved['gold'], GOLD)
        self.assertEqual(saved['witnesses'], json.loads(json.dumps(witnesses(), default=str)))
        expected = set()
        for case in CASES:
            for representation in ('numbered-json', 'numbered-text'):
                for model in ('super', 'lightning'):
                    expected.add((case, representation, model,
                                  packet(case)['segments'][0]['source_sha256'],
                                  hashlib.sha256(prompt(case, representation).encode()).hexdigest(),
                                  hashlib.sha256(wire(model, case, representation)).hexdigest()))
        actual = {(row['case'], row['representation'], row['model'], row['source_sha256'],
                   row['prompt_sha256'], row['wire_sha256']) for row in saved['requests']}
        self.assertEqual(len(saved['requests']), 24)
        self.assertEqual(actual, expected)
        self.assertEqual(saved['live_requests'], 0)
