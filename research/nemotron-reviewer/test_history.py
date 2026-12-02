import unittest
from nemotron_history import project_history, initial_messages, followup_messages, score_followup

class HistoryTests(unittest.TestCase):
    def test_prior_visible_answer_preserved_without_reasoning(self):
        messages = initial_messages()
        prior = {'role':'assistant','content':'visible answer','reasoning_content':'private trace','reasoning':'other trace'}
        result = followup_messages(messages, prior)
        self.assertEqual(result[:-2], messages)
        self.assertEqual(result[-2], {'role':'assistant','content':'visible answer'})
        self.assertEqual(prior['reasoning_content'], 'private trace')
        self.assertEqual(result[-1]['role'], 'user')

    def test_tool_history_outside_this_experiment(self):
        for message in ({'role':'tool','content':'result'}, {'role':'assistant','content':'answer','tool_calls':[{}]}, {'role':'assistant','content':None}):
            with self.assertRaises(ValueError):
                project_history([message])

    def test_followup_semantic_oracle_requires_exact_types(self):
        self.assertTrue(score_followup('{"true":true,"false":true,"negative":false}'))
        self.assertFalse(score_followup('{"true":1,"false":true,"negative":false}'))
        self.assertFalse(score_followup('{"true":true,"false":true,"negative":false,"extra":0}'))
        self.assertFalse(score_followup('{"true":false,"false":true,"negative":false}'))
        self.assertFalse(score_followup('{"true":false,"true":true,"false":true,"negative":false}'))

    def test_wire_payload_preserves_visible_history_and_json_mode(self):
        from history_probe import payload
        import json
        prior = {'role':'assistant','content':'visible','reasoning_content':'not sent'}
        messages = followup_messages(initial_messages(),prior)
        wire = json.loads(payload(messages))
        self.assertEqual(wire['messages'],messages)
        self.assertEqual(wire['response_format'],{'type':'json_object'})
        self.assertEqual(wire['chat_template_kwargs'],{'enable_thinking':True})
        self.assertNotIn('tools',wire)
        self.assertEqual(wire['model'],'nvidia/nemotron-3.5-lightning-30b-a3b')

    def test_expanded_total_cap_preserves_all_other_wire_fields(self):
        import json
        from history_probe import payload
        messages=initial_messages()
        base=json.loads(payload(messages))
        raised=json.loads(payload(messages,output_cap=16000))
        self.assertEqual(base.pop('max_tokens'),8192)
        self.assertEqual(raised.pop('max_tokens'),16000)
        self.assertEqual(base,raised)
        for invalid in (True,0,-1,'16000'):
            with self.assertRaises(ValueError): payload(messages,output_cap=invalid)

    def test_explicit_thinking_budget_reserves_answer_space(self):
        import json
        from history_probe import payload
        messages=initial_messages()
        base=json.loads(payload(messages,output_cap=16000))
        split=json.loads(payload(messages,output_cap=16000,thinking_budget=12000))
        self.assertEqual(split.pop('thinking_token_budget'),12000)
        self.assertEqual(base,split)
        for invalid in (True,0,16000,16001):
            with self.assertRaises(ValueError):
                payload(messages,output_cap=16000,thinking_budget=invalid)

    def test_length_terminal_is_not_failed_journal_write(self):
        from unittest.mock import Mock
        from history_probe import save_stop
        journal=Mock()
        row={'finish':'length','stream_done':True}
        save_stop(row,journal,[],b'wire')
        journal.save.assert_not_called()
        self.assertNotIn('capture_sha256',row)
        row['finish']='stop'
        save_stop(row,journal,[],b'wire')
        journal.save.assert_called_once_with(row,[],b'wire')

    def test_hosted_full_generation_policy(self):
        from history_probe import payload, read_events
        import json, io
        from stream_evidence import StreamEvidence
        from wire_debug import MAX_RESPONSE
        baseline=json.loads(payload(initial_messages()))
        full=json.loads(payload(initial_messages(),output_cap=32768,unrestricted_reasoning=True))
        self.assertEqual(full.pop('reasoning_budget'),-1)
        self.assertEqual(full.pop('max_tokens'),32768)
        baseline.pop('max_tokens')
        self.assertEqual(baseline,full)
        with self.assertRaises(ValueError):
            payload(initial_messages(),output_cap=32768,unrestricted_reasoning=True,thinking_budget=12000)
        # A long valid synthetic SSE stream must not hit the old 2 MiB limit.
        event={'choices':[{'index':0,'delta':{'reasoning_content':'x'*2000}}]}
        wire=(('data: '+json.dumps(event)+'\n\n').encode()*1100)+b'data: [DONE]\n\n'
        self.assertGreater(len(wire),2*1024*1024)
        self.assertLess(len(wire),MAX_RESPONSE)
        evidence=StreamEvidence({})
        self.assertEqual(len(read_events(io.BytesIO(wire),evidence)),1100)
        self.assertTrue(evidence.done)
