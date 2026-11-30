"""Regression tests for explicit framing and constrained MobileLLM requests."""
import unittest

from run import completion_body, format_prompt, finish_reason


class MobilePromptTests(unittest.TestCase):
    def test_framing_uses_actual_llama_special_tokens(self):
        self.assertEqual(
            format_prompt('square'),
            '<|begin_of_text|><|start_header_id|>user<|end_header_id|>\n\nsquare'
            '<|eot_id|><|start_header_id|>assistant<|end_header_id|>\n\n',
        )

    def test_invalid_rendered_prompt_is_rejected(self):
        with self.assertRaises(ValueError):
            completion_body('rotation', [27, 91, 29])

    def test_completion_schema_matches_existing_witness_types(self):
        tokens = [128000, 128006, 882, 128007, 198, 1, 128009, 128006, 78191, 128007, 271]
        for role, kind in [('dispatch', 'string'), ('rotation', 'number'), ('wake', ['number', 'null'])]:
            with self.subTest(role=role):
                body = completion_body(role, tokens)
                self.assertEqual(body['prompt'], tokens)
                self.assertEqual(body['json_schema']['items']['type'], kind)
                self.assertEqual(body['n_predict'], 128)

    def test_length_limit_never_counts_as_complete(self):
        self.assertEqual(finish_reason({'stop_type': 'eos'}), 'stop')
        self.assertEqual(finish_reason({'stop_type': 'limit'}), 'length')
        self.assertEqual(finish_reason({}), 'unknown')
