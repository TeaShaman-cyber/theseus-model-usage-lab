import hashlib
import json
import unittest
from cpu_quality import prompt_for
from packet import source
from presentation_transfer import prompt, wire, ARMS, PRODUCER

class PresentationTransferTests(unittest.TestCase):
    def test_exact_pinned_prompts_and_isolated_changes(self):
        base=prompt_for('a','numbered')
        self.assertEqual(prompt('json'),base)
        literal=prompt('text')
        self.assertEqual(hashlib.sha256(literal.encode()).hexdigest(),'c7aabc7a92f21f2305aef6f3305a1419b9a1df315cfed7509a0427e075f274ff')
        self.assertEqual(prompt('producer'),literal+PRODUCER)
        _,encoded=base.rstrip('\n').rsplit('\n',1)
        numbered=json.loads(encoded)['segments'][0]['numbered_text']
        self.assertEqual(''.join(line.split(' | ',1)[1] for line in numbered.splitlines(keepends=True)),source('a'))
        self.assertTrue(literal.endswith(numbered))
        self.assertIn("if not stats['valid']:raise ValueError('no valid spans')",PRODUCER)
        params=[]
        for arm in ARMS:
            body=json.loads(wire(arm))
            self.assertEqual(body.pop('messages'),[{'role':'user','content':prompt(arm)}])
            self.assertNotIn('max_tokens',body)
            self.assertNotIn('tools',body)
            self.assertNotIn('thinking_token_budget',body)
            params.append(body)
        self.assertTrue(all(x==params[0] for x in params))
        with self.assertRaises(ValueError):wire('unregistered')
