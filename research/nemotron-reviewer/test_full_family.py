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

    def test_literal_source_preserves_evidence_and_output_mode_is_independent(self):
        from packet import source
        from family_calibration import text_prompt
        for case in ('a','b'):
            task=prompt_for(case,'numbered')
            prefix,encoded=task.rstrip('\n').rsplit('\n',1)
            view=json.loads(encoded);segment=view['segments'][0]
            literal=text_prompt(case)
            self.assertTrue(literal.startswith(prefix+'\n'))
            self.assertTrue(literal.endswith(segment['numbered_text']))
            self.assertEqual(''.join(line.split(' | ',1)[1] for line in segment['numbered_text'].splitlines(keepends=True)),source(case))
            for field in ('path','source_sha256','start','end'):
                self.assertIn(f'{field}: {segment[field]}\n',literal)
            for field in ('target','completeness','qa_coverage'):
                self.assertIn(f'{field}: {view[field]}\n',literal)
            baseline=payload([{'role':'user','content':task}])
            plain=json.loads(full_wire('super',case,baseline,minimal=True,representation='numbered-text'))
            free=json.loads(full_wire('super',case,baseline,minimal=True,representation='numbered-text',json_mode=False))
            self.assertEqual(plain['messages'],[{'role':'user','content':literal}])
            self.assertEqual(plain.pop('response_format'),{'type':'json_object'})
            self.assertEqual(plain,free)
