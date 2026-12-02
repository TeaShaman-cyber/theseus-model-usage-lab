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
