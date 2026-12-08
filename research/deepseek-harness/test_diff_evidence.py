import json
import unittest

from diff_evidence import delivered_diff_lines
from review_recovery import recover_turn
from test_review_recovery import fixture, RAW, enc, sha

DIFF = """diff --git a/a.py b/a.py
index 1111111..2222222 100644
--- a/a.py
+++ b/a.py
@@ -1,3 +1,3 @@
 x = 1
-old = 2
+y = 2
 z = 3
@@ -5 +5 @@
-old = 5
+new = 5
diff --git a/b.py b/b.py
new file mode 100644
index 0000000..1111111
--- /dev/null
+++ b/b.py
@@ -0,0 +1 @@
+hello
diff --git a/gone.py b/gone.py
deleted file mode 100644
index 1111111..0000000
--- a/gone.py
+++ /dev/null
@@ -1 +0,0 @@
-removed
"""
SRC = {"a.py":"x = 1\ny = 2\nz = 3\ngap\nnew = 5\n",
       "b.py":"hello\n", "review.diff":DIFF}

class DiffTests(unittest.TestCase):
    def test_complete(self):
        self.assertEqual(delivered_diff_lines(SRC,"review.diff",set(range(1,26))),
                         {"a.py":{1,2,3,5},"b.py":{1}})
    def test_partial(self):
        self.assertEqual(delivered_diff_lines(SRC,"review.diff",{5,6,7,8,9,25}),
                         {"a.py":{1,2,3}})
    def test_removed_and_headers_not_evidence(self):
        self.assertEqual(delivered_diff_lines(SRC,"review.diff",{1,4,7,10,11,25}),{})
    def test_mismatch_refused(self):
        with self.assertRaises(ValueError):
            delivered_diff_lines(dict(SRC, **{"a.py":SRC["a.py"].replace("y = 2","y = 9")}),"review.diff",{6})
    def test_count_mismatch(self):
        with self.assertRaises(ValueError):
            delivered_diff_lines(dict(SRC, **{"review.diff":DIFF.replace("-1,3 +1,3","-1,4 +1,3")}),"review.diff",{6})
    def test_unsupported_rename(self):
        with self.assertRaises(ValueError):
            delivered_diff_lines({"a.py":"a\n","review.diff":"diff --git a/b.py b/a.py\nsimilarity index 100%\nrename from b.py\nrename to a.py\n"},"review.diff",{2})
    def test_opt_in_and_partial_delivery(self):
        receipt,wire,raw,term=fixture()
        for lines,expected in [({8},"RECOVERED_REVIEW"),({7},"RECOVERED_TEXT_NEEDS_REPAIR")]:
            messages=[{"role":"assistant","tool_calls":[{"id":"d","function":{"name":"read","arguments":'{"file_path":"review.diff"}'}}]},
                      {"role":"tool","tool_call_id":"d","content":"<content>\n"+"\n".join(f"{n}: {DIFF.splitlines()[n-1]}" for n in sorted(lines))+"\n</content>"}]
            wire=enc({"messages":messages});r=dict(receipt,request_sha256=sha(wire))
            baseline=recover_turn(r,wire,raw,term,sources=SRC,targets={"a.py"},root="/repo")
            self.assertEqual(baseline["disposition"],"RECOVERED_TEXT_NEEDS_REPAIR")
            actual=recover_turn(r,wire,raw,term,sources=SRC,targets={"a.py"},root="/repo",diff_path="review.diff")
            self.assertEqual(actual["disposition"],expected)
            self.assertEqual(actual["direct_target_lines_observed"],0)
            self.assertEqual(actual["diff_target_lines_observed"],int(8 in lines))
            self.assertEqual(actual["semantic_adjudication"],"PENDING")

    def test_native_git_modified_added_deleted(self):
        import subprocess
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            def git(*args):
                return subprocess.check_output(['git','-C',td,*args],stderr=subprocess.DEVNULL)
            git('init','-q')
            lines=[f'line {i}' for i in range(1,31)]
            (root/'a.py').write_text('\n'.join(lines)+'\n')
            (root/'gone.py').write_text('removed\n')
            git('add','--all')
            git('-c','user.name=Fixture','-c','user.email=fixture@example.invalid','-c','commit.gpgsign=false','commit','-qm','base')
            lines[1]='second changed';lines[26]='twenty-seventh changed'
            (root/'a.py').write_text('\n'.join(lines)+'\n')
            (root/'gone.py').unlink()
            (root/'b.py').write_text('without final newline')
            git('add','--all')
            diff=git('diff','--cached','--no-ext-diff','--no-textconv','--no-color','--no-renames','--unified=1').decode()
            sources={k:(root/k).read_text() for k in ('a.py','b.py')}
            sources['review.diff']=diff
            self.assertEqual(delivered_diff_lines(sources,'review.diff',set(range(1,len(diff.splitlines())+1))),
                             {'a.py':{1,2,3,26,27,28},'b.py':{1}})
    def test_union_does_not_double_count(self):
        receipt,wire,raw,term=fixture()
        messages=json.loads(wire)['messages']
        messages.extend([{'role':'assistant','tool_calls':[{'id':'d','function':{'name':'read','arguments':'{"file_path":"review.diff"}'}}]},
                         {'role':'tool','tool_call_id':'d','content':'<content>\n8: +y = 2\n</content>'}])
        wire=enc({'messages':messages});r=dict(receipt,request_sha256=sha(wire))
        actual=recover_turn(r,wire,raw,term,sources=SRC,targets={'a.py'},root='/repo',diff_path='review.diff')
        self.assertEqual(actual['direct_target_lines_observed'],2)
        self.assertEqual(actual['diff_target_lines_observed'],1)
        self.assertEqual(actual['target_lines_observed'],2)
