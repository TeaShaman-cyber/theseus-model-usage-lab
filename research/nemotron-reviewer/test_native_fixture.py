import unittest
from native_fixture import dispatch, project, NAME

class NativeFixtureTests(unittest.TestCase):
    def test_constant_only(self):
        self.assertEqual(dispatch('tools/call',{'name':'fixture_value','arguments':{}})['content'],[{'type':'text','text':'17'}])
        for p in ({'name':'other','arguments':{}},{'name':'fixture_value','arguments':{'value':1}}):
            with self.assertRaises(ValueError): dispatch('tools/call',p)
    def test_tool_identity_preserved(self):
        call={'id':'fixture_1','type':'function','function':{'name':NAME,'arguments':'{}'}}
        raw=[{'role':'user','content':'question'},{'role':'assistant','content':None,'reasoning_content':'marker','tool_calls':[call]},{'role':'tool','tool_call_id':'fixture_1','name':NAME,'content':'17'}]
        a=project(raw,True); b=project(raw,False)
        self.assertEqual(a[-1],{'role':'tool','tool_call_id':'fixture_1','content':'17'})
        self.assertEqual(a[-2]['tool_calls'],b[-2]['tool_calls']); self.assertEqual(a[-2]['reasoning_content'],'marker'); self.assertNotIn('reasoning_content',b[-2]); self.assertIn('name',raw[-1])
        with self.assertRaises(ValueError): project([*raw[:-1],{**raw[-1],'tool_call_id':'wrong'}],False)

    def test_native_wire_uses_exact_fixture_name(self):
        import json
        from tool_history_probe import fixture_wire
        from tool_history import assemble_call
        body=json.loads(fixture_wire([{'role':'user','content':'question'}],True,native=True))
        self.assertEqual(body['tools'][0]['function']['name'],NAME)
        self.assertEqual(body['tool_choice'],'auto')
        events=[{'choices':[{'index':0,'delta':{'tool_calls':[{'index':0,'id':'call_native','type':'function','function':{'name':NAME,'arguments':'{}'}}]}}]}]
        self.assertEqual(assemble_call(events,native=True)['tool_calls'][0]['id'],'call_native')
        with self.assertRaises(ValueError): assemble_call(events)

    def test_live_fixture_requires_exact_previous_call_and_result(self):
        from native_fixture_live import admit
        from native_fixture_keyless import TASK
        from native_history import MODEL, CAP
        from tool_history_probe import fixture_schema
        call={'id':'call_native','type':'function','function':{'name':NAME,'arguments':'{}'}}
        original=[{'role':'user','content':TASK}]
        body={'model':MODEL,'stream':True,'max_tokens':CAP,'chat_template_kwargs':{'enable_thinking':True},'tools':[fixture_schema(True)],'messages':original}
        self.assertEqual(admit(body,None),original)
        prior={'role':'assistant','content':None,'tool_calls':[call],'reasoning_content':'marker'}
        history=original+[prior,{'role':'tool','tool_call_id':'call_native','content':'17'}]
        projected=admit({**body,'messages':history},prior)
        self.assertEqual(projected[-1]['content'],'17');self.assertNotIn('reasoning_content',projected[-2]);self.assertEqual(projected[-2]['tool_calls'],[call])
        with self.assertRaises(ValueError): admit({**body,'messages':history[:-1]},prior)
        with self.assertRaises(ValueError): admit({**body,'tools':[fixture_schema(True),{}]},None)
        with self.assertRaises(ValueError): admit({**body,'messages':[{'role':'user','content':'different task'}]},None)
