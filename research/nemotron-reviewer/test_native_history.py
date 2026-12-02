import json
import unittest
from native_history import native_messages, MODEL, CAP

class NativeHistoryTests(unittest.TestCase):
    def test_native_reasoning_removed_only_from_projection(self):
        raw = {'model':MODEL,'stream':True,'max_tokens':CAP,'chat_template_kwargs':{'enable_thinking':True},'messages':[{'role':'user','content':'question'},{'role':'assistant','content':'answer','reasoning_content':'marker'}]}
        before = json.dumps(raw)
        self.assertEqual(native_messages(raw),[{'role':'user','content':'question'},{'role':'assistant','content':'answer'}])
        self.assertEqual(json.dumps(raw),before)
    def test_wrong_model_or_tool_request_rejected(self):
        raw = {'model':MODEL,'stream':True,'max_tokens':CAP,'chat_template_kwargs':{'enable_thinking':True},'messages':[]}
        for change in ({'model':'other'},{'tools':[{}]},{'stream':False},{'max_tokens':CAP+1},{'thinking':{'type':'enabled'}}):
            with self.assertRaises(ValueError):
                native_messages({**raw,**change})
