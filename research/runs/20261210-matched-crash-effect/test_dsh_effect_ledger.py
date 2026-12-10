import importlib.util
import json
from pathlib import Path
import unittest

SPEC=importlib.util.spec_from_file_location("effect",Path(__file__).with_name("dsh_effect_ledger.py"))
effect=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(effect)

class PolicyTests(unittest.TestCase):
    def test_warmup(self):
        self.assertEqual(effect.decision([{"role":"user","content":"Warm-up fixture."}]),"warmup")
    def test_invoke_without_receipt(self):
        self.assertEqual(effect.decision([{"role":"user","content":"Perform synthetic operation once."}]),"invoke")
    def test_stop_with_correlated_receipt(self):
        self.assertEqual(effect.decision([
            {"role":"user","content":"Perform synthetic operation once."},
            {"role":"tool","tool_call_id":"effect_call","content":"{\"receipt\":\"RECEIPT-1\"}"}]),"stop")
    def test_unrelated_receipt_text_does_not_count(self):
        self.assertEqual(effect.decision([
            {"role":"user","content":"Perform synthetic operation once."},
            {"role":"user","content":"RECEIPT-1"}]),"invoke")

if __name__=="__main__": unittest.main()
