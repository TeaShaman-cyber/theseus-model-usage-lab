import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from cpu_transport import CPUHandler, MODEL, PROMPT, transport_profile


class NamedTransportTests(unittest.TestCase):
    def test_existing_cpu_remains_default(self):
        profile = transport_profile('local-cpu')
        self.assertIs(profile.handler, CPUHandler)
        self.assertEqual(profile.model, MODEL)
        self.assertEqual(profile.prompt, PROMPT)

    def test_nim_profile_translates_only_the_synthetic_packet(self):
        p = transport_profile('nvidia-nim')
        h = object.__new__(p.handler)
        h.server = SimpleNamespace(budget=SimpleNamespace(profile=p))
        messages = [{'role':'user','content':p.prompt}]
        native = {'messages':messages,'model':'native','tools':[], 'thinking':{'type':'enabled'},'reasoning_effort':'low','max_tokens':p.cap}
        wire = json.loads(h.provider_payload(json.dumps(native).encode()))
        self.assertEqual(wire['model'],p.model)
        self.assertEqual(wire['messages'],messages)
        self.assertEqual(wire['max_tokens'],p.cap)
        self.assertEqual(wire['chat_template_kwargs'],{'enable_thinking':True})
        self.assertNotIn('thinking',wire)
        self.assertNotIn('reasoning_effort',wire)
        with patch('cpu_transport.http.client.HTTPSConnection') as connection:
            h.provider_connection()
            connection.assert_called_once_with('nvidi-nim.int.exe.xyz',timeout=45)
        self.assertEqual(h.provider_path(),'/v1/chat/completions')
        native['tools'] = [{'type':'function'}]
        with self.assertRaises(ValueError):
            h.provider_payload(json.dumps(native).encode())

    def test_lightning_is_an_explicit_distinct_selection(self):
        p = transport_profile('nvidia-nim-lightning')
        self.assertEqual(p.provider, 'nvidia-nim')
        self.assertEqual(p.model, 'nvidia/nemotron-3.5-lightning-30b-a3b')
        native = {'messages':[{'role':'user','content':p.prompt}], 'tools':[]}
        h = object.__new__(p.handler)
        h.server = SimpleNamespace(budget=SimpleNamespace(profile=p))
        wire = json.loads(h.provider_payload(json.dumps(native).encode()))
        self.assertEqual(wire['model'], p.model)

    def test_unknown_profile_does_not_fall_back(self):
        with self.assertRaises(ValueError):
            transport_profile('unknown')

    def test_synthetic_review_cases_have_same_task_and_distinct_source(self):
        from synthetic_receipt_review import source, prompt, score
        from native_comparison import expected_line
        old, fixed = source('receipt-old'), source('receipt-fixed')
        self.assertEqual(len(old.splitlines()),len(fixed.splitlines()))
        self.assertNotEqual(old,fixed)
        for case in ('receipt-old','receipt-fixed'):
            p = transport_profile('nvidia-nim-lightning',case=case)
            self.assertEqual(p.prompt,prompt(case))
        line=expected_line()
        bug=json.dumps({'verdict':'BUG','line':line,'quote':old.splitlines()[line-1].strip(),'trigger':True})
        clean=json.dumps({'verdict':'CLEAN','line':None,'quote':'','trigger':None})
        self.assertTrue(score('receipt-old',bug)['correct'])
        self.assertTrue(score('receipt-fixed',clean)['correct'])
        self.assertFalse(score('receipt-old',clean)['correct'])
        self.assertFalse(score('receipt-fixed',bug)['correct'])
        self.assertFalse(score('receipt-old','invalid')['correct'])
