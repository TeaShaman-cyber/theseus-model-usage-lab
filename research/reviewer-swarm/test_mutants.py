"""Candidate-input parsing and mutation experiment accounting."""
import unittest

from mutants import candidates, enumerate_inputs, make_state, paired, replace_once


class MutationWitnessTests(unittest.TestCase):
    def test_candidate_parser_accepts_only_bounded_typed_data(self):
        self.assertEqual(candidates('[["valid",true,false]]', 'stop'), [('valid', True, False)])
        for invalid in ('[["valid",1,false]]', '[["other",true,false]]', 'null', '[[]]', '[1]'):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                candidates(invalid, 'stop')
        with self.assertRaises(ValueError):
            candidates('[["none",false,false]]', 'length')
        self.assertEqual(candidates('[]', 'stop'), [])

    def test_state_grid_and_exact_replacement(self):
        grid = enumerate_inputs()
        self.assertEqual(len(grid), 16)
        self.assertEqual(len(set(grid)), 16)
        state = make_state(('valid', True, False))
        self.assertIsInstance(state['recovery'], dict)
        self.assertIsNotNone(state['pending_ack'])
        self.assertEqual(state['banked_reads'], [])
        self.assertEqual(replace_once('a or b', 'or', 'and'), 'a and b')
        with self.assertRaises(ValueError):
            replace_once('a or b or c', 'or', 'and')

    def test_difference_counts_domain_outcomes_not_error_messages(self):
        a = 'class StateError(ValueError): pass\ndef _validate_state(raw): raise StateError("old")'
        b = a.replace('old', 'new')
        self.assertEqual(paired(a, b, 'validate', [('none', False, False)])[0]['different'], False)
        c = a.replace('raise StateError("old")', 'return raw')
        self.assertEqual(paired(a, c, 'validate', [('none', False, False)])[0]['different'], True)

    def test_generation_contract_is_bounded_and_only_for_mutations(self):
        from swarm import generation_options
        plain = generation_options('jit')
        self.assertNotIn('grammar', plain)
        body = generation_options('mutation-constrained')
        self.assertEqual(body['max_tokens'], 128)
        self.assertIn('triple (ws "," ws triple){0,3}', body['grammar'])
        self.assertIn('wrong_kind', body['grammar'])
