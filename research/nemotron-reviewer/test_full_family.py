import json
import unittest
from cpu_quality import prompt_for
from history_probe import payload
from family_calibration import full_wire

class FullFamilyTests(unittest.TestCase):
    def test_exact_recorded_and_minimal_context_arms(self):
        task=prompt_for('a','numbered')
        messages=[{'role':'system','content':'Review harness metadata'},{'role':'user','content':task}]
        baseline=payload(messages)
        full=json.loads(full_wire('super','a',baseline))
        self.assertEqual(full['messages'],messages)
        self.assertEqual(full['max_tokens'],131072)
        self.assertEqual(full['reasoning_effort'],'high')
        self.assertNotIn('chat_template_kwargs',full)
        self.assertNotIn('thinking_token_budget',full)
        self.assertEqual(full['response_format'],{'type':'json_object'})
        minimal=json.loads(full_wire('super','a',baseline,minimal=True))
        self.assertEqual(minimal.pop('messages'),[messages[1]])
        full.pop('messages')
        self.assertEqual(full,minimal)
    def test_reject_unpinned_or_modified_baseline(self):
        with self.assertRaises(ValueError):
            full_wire('super','a',payload([{'role':'user','content':prompt_for('b','numbered')}]))
        with self.assertRaises(ValueError):
            full_wire('super','a',payload([{'role':'user','content':prompt_for('a','numbered')}],output_cap=16000))
