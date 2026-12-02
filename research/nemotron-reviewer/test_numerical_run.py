import unittest
from unittest.mock import patch

from numerical_pairs import CASES
from numerical_run import plan, stop_reason, verify_plan


class NumericalRunTests(unittest.TestCase):
    def test_counterbalanced_frozen_plan(self):
        rows = plan()
        self.assertEqual(len(rows), 48)
        self.assertEqual(len({r['id'] for r in rows}), 48)
        for model in ('super', 'lightning'):
            for case in CASES:
                sub = [r for r in rows if r['model'] == model and r['case'] == case]
                self.assertEqual([r['repeat'] for r in sub], [1, 1, 2, 2])
                self.assertEqual([r['representation'] for r in sub[:2]],
                                 [r['representation'] for r in reversed(sub[2:])])
        verify_plan(rows)
        with self.assertRaises(ValueError):
            verify_plan(rows[:-1])
        changed = [dict(r) for r in rows]
        changed[0]['wire_sha256'] = '0' * 64
        with self.assertRaises(ValueError):
            verify_plan(changed)

    def test_stop_on_refusal_or_cost_not_invalid_model_answer(self):
        self.assertEqual(stop_reason({'http': 429}), 'provider_http_429')
        self.assertEqual(stop_reason({'http': 200, 'estimated_cost': 0.001}), 'positive_cost')
        self.assertEqual(stop_reason({'http': 200, 'cost': 0.001}), 'positive_cost')
        self.assertEqual(stop_reason({'http': None}), 'provider_http_None')
        self.assertIsNone(stop_reason({'http': 200, 'completed': False}))
        self.assertIsNone(stop_reason({'http': 200, 'quality': {'accepted': False}}))

    def test_refusal_stops_before_next_pair(self):
        import json
        from pathlib import Path
        import tempfile
        from numerical_run import run
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / 'run'
            def fake(_folder, model, _case, **_kwargs):
                return {'http': 429 if model == 'super' else 200, 'completed': False}
            with patch('numerical_run.exchange', side_effect=fake) as mocked:
                result = run(root)
            self.assertEqual(mocked.call_count, 2)
            self.assertEqual(result['status'], 'STOPPED')
            self.assertEqual(result['stop_reason'], 'provider_http_429')
            self.assertEqual(len(result['rows']), 2)
            self.assertEqual(json.loads((root / 'result.json').read_text()), result)
