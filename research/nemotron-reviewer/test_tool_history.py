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

    def test_fixed_dispatch_reserves_once_and_rejects_other_schema(self):
        import http.client
        import json
        import os
        import tempfile
        from pathlib import Path
        from tool_history_probe import reserve_fixture
        from tool_history import TOOL
        from wire_debug import WireDebug
        from cpu_transport import NIM_LIGHTNING_MODEL
        conn=http.client.HTTPSConnection('nvidi-nim.int.exe.xyz')
        with tempfile.TemporaryDirectory() as d:
            fd=os.open(d,os.O_RDONLY|os.O_DIRECTORY)
            try:
                debug=WireDebug(fd); row={}
                body={'model':NIM_LIGHTNING_MODEL,'messages':[],'tools':[TOOL]}
                with self.assertRaises(ValueError):
                    reserve_fixture(debug,conn,json.dumps({**body,'tools':[{}]}).encode(),row)
                self.assertFalse((Path(d)/'dispatch-reservation.json').exists())
                wire=json.dumps(body).encode();reserve_fixture(debug,conn,wire,row)
                self.assertEqual(row['dispatch_status'],'RESERVED')
                with self.assertRaises(FileExistsError):
                    reserve_fixture(debug,conn,wire,{})
            finally: os.close(fd);conn.close()
