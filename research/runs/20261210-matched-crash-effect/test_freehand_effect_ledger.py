import importlib.util
from pathlib import Path
import unittest

SPEC=importlib.util.spec_from_file_location("effect",Path(__file__).with_name("freehand_effect_ledger.py"))
effect=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(effect)

class PolicyTests(unittest.TestCase):
    def test_warmup(self):
        self.assertEqual(effect.decision([{"type":"message","role":"user","content":[{"type":"input_text","text":"Warm-up fixture."}]}]),"warmup")
    def test_invoke_without_receipt(self):
        self.assertEqual(effect.decision([{"type":"message","role":"user","content":[{"type":"input_text","text":effect.TASK}]}]),"invoke")
    def test_stop_with_tool_receipt(self):
        self.assertEqual(effect.decision([
            {"type":"message","role":"user","content":[{"type":"input_text","text":effect.TASK}]},
            {"type":"function_call_output","call_id":"call_bash_1","output":"RECEIPT-1"}]),"stop")
    def test_user_receipt_text_does_not_count(self):
        self.assertEqual(effect.decision([
            {"type":"message","role":"user","content":[{"type":"input_text","text":effect.TASK+" RECEIPT-1"}]}]),"invoke")

if __name__=="__main__": unittest.main()
