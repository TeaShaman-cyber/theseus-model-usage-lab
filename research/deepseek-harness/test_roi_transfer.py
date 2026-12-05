import json
import unittest
from roi_transfer import ORIGINAL, GRAMMAR, evidence, prompts, payload, score, PATCHES, SOURCE_SHA256
from symbol_evidence import index
import hashlib

class ROITransferTests(unittest.TestCase):
    def test_exact_past_fixture_and_dependency_closure(self):
        self.assertEqual(hashlib.sha256(ORIGINAL.encode()).hexdigest(), SOURCE_SHA256)
        nodes, _, _ = index({'forum_state.py': ORIGINAL})
        for role in PATCHES:
            packet = evidence(role)
            self.assertEqual(packet['qa_coverage'], 'UNKNOWN')
            self.assertEqual(packet['completeness'], 'UNKNOWN')
            self.assertIn(packet['seed'], packet['symbols'])
            self.assertTrue(all(x['source_sha256'] == SOURCE_SHA256 for x in packet['segments']))
            self.assertEqual(set(packet['symbols']), {f'forum_state.py:{x["symbol"]}' for x in packet['segments']})
            self.assertTrue(all(x['text'] == ''.join(ORIGINAL.splitlines(keepends=True)[x['start']-1:x['end']]) for x in packet['segments']))
        self.assertIn('forum_state.py:load_state', evidence('ackable')['symbols'])
    def test_same_task_and_generation_constraints(self):
        a,b = prompts('guard-type')
        self.assertEqual(a.split('def _validate_state(',1)[0], b.split('Evidence graph:',1)[0])
        wire = json.loads(payload(b'{"messages":[{"role":"user","content":"fixture"}]}'))
        self.assertEqual((wire['max_tokens'],wire['seed'],wire['temperature'],wire['grammar']), (128,7,0,GRAMMAR))
        self.assertTrue(wire['stream'])
        self.assertFalse(wire['cache_prompt'])
        self.assertNotIn('gold', b)
    def test_oracle_not_format_oracle(self):
        self.assertFalse(score('guard-type','[]','stop')['detected'])
        self.assertTrue(score('guard-type','[]','stop')['valid'])
        self.assertFalse(score('guard-type','[]','length')['valid'])
        self.assertFalse(score('guard-type','[["scalar",true,false]]','stop',complete=False)['valid'])
        self.assertFalse(score('ackable','[["none",false,false]]','stop')['detected'])
