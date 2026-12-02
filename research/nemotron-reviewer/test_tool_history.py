import unittest
from tool_history import assemble_call, continuation, score

CALL = {'id':'call_fixture','type':'function','function':{'name':'fixture_value','arguments':'{}'}}

class ToolHistoryTests(unittest.TestCase):
    def test_fragmented_call_is_correlated(self):
        events = [{'choices':[{'index':0,'delta':{'reasoning_content':'marker','tool_calls':[{'index':0,'id':'call_fixture','type':'function','function':{'name':'fixture_value','arguments':'{'}}]}}]}, {'choices':[{'index':0,'delta':{'tool_calls':[{'index':0,'function':{'arguments':'}'}}]}}]}]
        message = assemble_call(events)
        self.assertEqual(message['tool_calls'],[CALL])
        self.assertEqual(message['reasoning_content'],'marker')
    def test_two_projections_preserve_call_and_result(self):
        message={'role':'assistant','content':None,'tool_calls':[CALL],'reasoning_content':'marker'}
        a=continuation(message,True); b=continuation(message,False)
        self.assertEqual(a[-1],{'role':'tool','tool_call_id':'call_fixture','content':'17'})
        self.assertEqual(a[-1],b[-1]);self.assertEqual(a[-2]['tool_calls'],b[-2]['tool_calls'])
        self.assertEqual(a[-2]['reasoning_content'],'marker');self.assertNotIn('reasoning_content',b[-2]);self.assertIn('reasoning_content',message)
    def test_unexpected_function_rejected(self):
        with self.assertRaises(ValueError):
            continuation({'role':'assistant','tool_calls':[{'id':'other','type':'function','function':{'name':'unknown','arguments':'{}'}}]},False)
    def test_answer(self):
        self.assertTrue(score('22'));self.assertFalse(score('17'));self.assertFalse(score('22.0'))
