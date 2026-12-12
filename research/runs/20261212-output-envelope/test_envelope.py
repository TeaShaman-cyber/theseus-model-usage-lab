import json
import unittest
from envelope import assess_envelope
from repository_review import assess

SOURCES={"allocation.py":"def total():\n    return 104\n"}
TARGETS=set(SOURCES)
OBSERVED={"allocation.py":{1,2}}
ROW=dict(path="allocation.py",line=2,quote="    return 104",trigger="sample",
         expected="88",observed="104")
RAW=json.dumps(dict(findings=[ROW],unresolved=["other cases unverified"]))
def fence(s):return "```json\n"+s+"\n```"

class Tests(unittest.TestCase):
    def check(self,s,observed=OBSERVED):
        return assess_envelope(s,SOURCES,TARGETS,observed)
    def test_raw_matches_strict(self):
        r=self.check(RAW)
        self.assertEqual(r["encoding"],"RAW_JSON")
        self.assertEqual(r["review"],assess(RAW,SOURCES,TARGETS,OBSERVED))
    def test_fenced_matches_strict(self):
        r=self.check(fence(RAW))
        self.assertEqual(r["encoding"],"JSON_FENCE")
        self.assertEqual(r["review"],assess(RAW,SOURCES,TARGETS,OBSERVED))
    def test_unresolved_retained(self):
        self.assertEqual(self.check(fence(RAW))["review"]["coverage"],"PARTIAL")
    def test_missing_reads_retained(self):
        r=self.check(fence(RAW),{})
        self.assertEqual(r["review"]["unread_target_lines"],{"allocation.py":[1,2]})
    def test_outer_whitespace(self):
        self.assertEqual(self.check(" \n"+fence(RAW)+"\n ")["encoding"],"JSON_FENCE")
    def test_crlf(self):
        self.assertEqual(self.check(fence(RAW).replace("\n","\r\n"))["encoding"],"JSON_FENCE")
    def test_extra_prose_rejected(self):
        for s in ("Here is JSON:\n"+fence(RAW),fence(RAW)+"\nDone.",RAW+"\nDone."):
            with self.subTest(s=s),self.assertRaises(ValueError):self.check(s)
    def test_multiple_payloads_rejected(self):
        for s in (fence(RAW)+"\n"+fence(RAW),fence(RAW+"\n"+RAW)):
            with self.subTest(s=s),self.assertRaises(ValueError):self.check(s)
    def test_missing_close_rejected(self):
        with self.assertRaises(ValueError):self.check("```json\n"+RAW)
    def test_unknown_language_rejected(self):
        with self.assertRaises(ValueError):self.check(fence(RAW).replace("```json","```text"))
    def test_duplicate_fields_rejected(self):
        with self.assertRaises(ValueError):self.check(fence('{"findings":[],"findings":[],"unresolved":[]}'))
    def test_bad_anchor_rejected(self):
        with self.assertRaises(ValueError):self.check(fence(json.dumps(dict(findings=[dict(ROW,quote="wrong")],unresolved=[]))))
    def test_bad_schema_rejected(self):
        for s in ('{"findings":[]}', '{"findings":[],"unresolved":[1]}','[]'):
            with self.subTest(s=s),self.assertRaises(ValueError):self.check(fence(s))
    def test_no_numeric_coercion(self):
        with self.assertRaises(ValueError):self.check(fence(json.dumps(dict(findings=[dict(ROW,line="2")],unresolved=[]))))
if __name__=="__main__":unittest.main()
