import hashlib,json,unittest
from review_recovery import recover_turn
def sha(x):return hashlib.sha256(x).hexdigest()
def enc(x):return json.dumps(x).encode()
SRC={"a.py":"x = 1\ny = 2\n"}
FIND={"path":"a.py","line":2,"quote":"y = 2","trigger":"t","expected":"e","observed":"o"}
RAW=json.dumps({"findings":[FIND],"unresolved":[]})
def fixture(content=RAW,finish="stop",done=True,delivery="WRITTEN",error=None,observed=True):
    messages=[{"role":"assistant","tool_calls":[{"id":"a","type":"function","function":{"name":"read","arguments":'{"file_path":"a.py"}'}}]},{"role":"tool","tool_call_id":"a","content":"<path>a.py</path>\n<content>\n1: x = 1\n2: y = 2\n</content>" if observed else "not delivered"}]
    wire=enc({"messages":messages})
    raw=b"data: "+enc({"choices":[{"index":0,"delta":{"content":content},"finish_reason":finish}]})+b"\n\n"+(b"data: [DONE]\n\n" if done else b"")
    terminal={"capture_status":"SAVED","bytes":len(raw),"response_sha256":sha(raw),"stream_done":done,"finish":finish,"http":200,"truncated":False,"downstream_delivery":delivery,"transport_error_class":error}
    term=enc(terminal)
    receipt={"request_sha256":sha(wire),"response_sha256":sha(raw),"terminal_sha256":sha(term),"response_bytes":len(raw),"stream_done":done,"finish":finish,"http":200,"truncated":False,"downstream_delivery":delivery,"transport_error_class":error,"final_sha256":sha(content.encode()) if finish=="stop" and done else None}
    return receipt,wire,raw,term
def evaluate(*args,**kwargs):
    return recover_turn(*fixture(*args,**kwargs),sources=SRC,targets=set(SRC),root="/repo")
class Tests(unittest.TestCase):
    def test_strict(self):
        r=evaluate()
        self.assertEqual(r["disposition"],"RECOVERED_REVIEW")
        self.assertEqual(r["semantic_adjudication"],"PENDING")
        self.assertEqual(r["original_final"],RAW)
    def test_fence(self):
        r=evaluate("stdout\n```json\n"+RAW+"\n```")
        self.assertEqual(r["disposition"],"RECOVERED_REVIEW")
        self.assertEqual(r["normalization"],"single_fence")
    def test_incomplete(self):
        self.assertEqual(evaluate(done=False)["disposition"],"NO_FINAL_LOCAL")
    def test_tool_turn(self):
        self.assertEqual(evaluate(finish="tool_calls")["disposition"],"NO_FINAL_LOCAL")
    def test_policy_error(self):
        self.assertEqual(evaluate(finish="tool_calls",error="ToolPolicyError")["disposition"],"POLICY_BLOCKED")
    def test_bad_anchor(self):
        self.assertEqual(evaluate(RAW.replace("y = 2","y ="))["disposition"],"RECOVERED_TEXT_NEEDS_REPAIR")
    def test_missing_delivery(self):
        self.assertEqual(evaluate(observed=False)["disposition"],"RECOVERED_TEXT_NEEDS_REPAIR")
    def test_bad_format(self):
        self.assertEqual(evaluate(RAW+"\n{}")["disposition"],"RECOVERED_TEXT_NEEDS_REPAIR")
    def test_corruption(self):
        r,w,b,t=fixture()
        with self.assertRaises(ValueError):recover_turn(r,w,b+b"corrupt",t,sources=SRC,targets=set(SRC),root="/repo")
    def test_complete_local_failed_delivery(self):
        r=evaluate(delivery="FAILED",error="BrokenPipeError")
        self.assertEqual(r["disposition"],"RECOVERED_REVIEW")
        self.assertEqual(r["downstream_delivery"],"FAILED")
    def test_terminal_disagreement(self):
        r,w,b,t=fixture()
        r["finish"]="tool_calls"
        with self.assertRaises(ValueError):recover_turn(r,w,b,t,sources=SRC,targets=set(SRC),root="/repo")

class RunTests(unittest.TestCase):
    def run_fixture(self, prior, last, original_final=None):
        from review_recovery import recover_run
        data={"one":prior,"two":last}
        turns=[dict(v[0],id=k) for k,v in data.items()]
        receipt={"status":"COMPLETED" if original_final else "INCOMPLETE","turns":turns,"final_text":original_final}
        return recover_run(receipt,lambda tid:data[tid][1:],sources=SRC,targets=set(SRC),root="/repo")
    def test_selected_original_final_before_last(self):
        r=self.run_fixture(fixture(),fixture(finish="tool_calls"),RAW)
        self.assertEqual(r["selected_turn"],"one")
        self.assertEqual(r["subsequent_turns"],1)
        self.assertEqual(r["disposition"],"RECOVERED_REVIEW")
        self.assertFalse(r["continuation_allowed"])
    def test_incomplete_never_promotes_old_final(self):
        r=self.run_fixture(fixture(),fixture(finish="tool_calls"))
        self.assertEqual(r["disposition"],"NO_FINAL_LOCAL")
    def test_prior_policy_block(self):
        r=self.run_fixture(fixture(finish="tool_calls",error="ToolPolicyError"),fixture(finish="tool_calls"))
        self.assertEqual(r["disposition"],"POLICY_BLOCKED")
    def test_corrupt_prior_rejected(self):
        a,w,b,t=fixture(finish="tool_calls")
        with self.assertRaises(ValueError):self.run_fixture((a,w,b+b"x",t),fixture())
    def test_unmatched_original_final(self):
        with self.assertRaises(ValueError):self.run_fixture(fixture(),fixture(finish="tool_calls"),RAW+"x")

class LargeFinalTests(unittest.TestCase):
    def test_recovery_matches_repository_journal_limit(self):
        value = {"findings": [], "unresolved": ["x" * (1024*1024+1)]}
        raw = json.dumps(value)
        result = evaluate(raw)
        self.assertEqual(result["disposition"], "RECOVERED_REVIEW")
        self.assertEqual(result["original_final"], raw)
        self.assertEqual(result["semantic_adjudication"], "PENDING")
