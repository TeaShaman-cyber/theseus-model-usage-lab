"""Scope feedback preserves the hard admission boundary and proposal identity."""
import json
from pathlib import Path
import tempfile
import unittest

from live import ToolPolicyError
from native_comparison import collect_proposals
from repository_relay import validate_proposals
from repository_scope_feedback import ScopeFeedback, DENIED_PATH, DENIAL_TEXT


def chunk(index, **fields):
    return {"choices":[{"index":0,"delta":{"tool_calls":[{"index":index,**fields}]}}]}


def call(index, cid, name, args):
    return chunk(index,id=cid,type="function",
                 function={"name":name,"arguments":json.dumps(args)})


def buffer(events):
    return [b"data: "+json.dumps(e).encode()+b"\n" for e in events]+[b"data: [DONE]\n"]


class ScopeFeedbackTests(unittest.TestCase):
    def test_mixed_batch_fragmented_denial_is_not_executable_outside_scope(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            feedback=ScopeFeedback(root)
            raw=[chunk(0,id="denied",type="function",function={"name":"read","arguments":'{"file_path":'}),
                 call(1,"allowed","grep",{"path":".","pattern":"fixture"}),
                 chunk(0,function={"arguments":'"../excluded.txt"}'})]
            original=json.loads(json.dumps(raw))
            projected,events,records=feedback.project(buffer(raw),raw)
            self.assertEqual(raw,original)
            self.assertEqual(len(records),1)
            self.assertEqual(list(collect_proposals(events)),
                [["read",json.dumps({"file_path":DENIED_PATH}),"denied"],
                 ["grep",json.dumps({"path":".","pattern":"fixture"}),"allowed"]])
            validate_proposals(events,root)
            self.assertNotIn(b"../excluded.txt",b"".join(projected))
            self.assertEqual(projected[-1],b"data: [DONE]\n")
            self.assertEqual(records[0]["id"],"denied")
            self.assertEqual(json.loads(records[0]["original_arguments"]),{"file_path":"../excluded.txt"})

    def test_only_correlated_denial_can_resume_and_original_history_is_restored(self):
        with tempfile.TemporaryDirectory() as directory:
            feedback=ScopeFeedback(Path(directory))
            events=[call(0,"x","glob",{"path":"../fixture","pattern":"*.txt"})]
            _,_,records=feedback.project(buffer(events),events)
            native=[{"role":"assistant","reasoning":"note","tool_calls":[{"id":"x","type":"function",
                "function":{"name":"glob","arguments":json.dumps(records[0]["native_arguments"])}}]},
                {"role":"tool","tool_call_id":"x","content":DENIAL_TEXT}]
            bad=json.loads(json.dumps(native));bad[-1]["content"]="missing file"
            with self.assertRaises(ToolPolicyError):feedback.restore(bad)
            restored=feedback.restore(native)
            self.assertEqual(json.loads(restored[0]["tool_calls"][0]["function"]["arguments"]),
                             {"path":"../fixture","pattern":"*.txt"})
            self.assertEqual(restored[0]["reasoning"],"note")
            self.assertEqual(restored[1],native[1])
            self.assertEqual(feedback.restore(native),restored)
            self.assertNotEqual(native[0]["tool_calls"][0],restored[0]["tool_calls"][0])

    def test_default_scope_and_non_path_failures_stay_hard_denials(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            events=[call(0,"x","read",{"file_path":"../excluded"})]
            with self.assertRaises(ToolPolicyError):validate_proposals(events,root)
            feedback=ScopeFeedback(root)
            for invalid in ([call(0,"x","write",{"file_path":"a"})],
                            [call(0,"x","read",{"file_path":"a"}),call(1,"x","read",{"file_path":"b"})],
                            [chunk(0,id="x",function={"name":"read","arguments":"{"})]):
                with self.assertRaises((ToolPolicyError,ValueError)):
                    feedback.project(buffer(invalid),invalid)

    def test_reserved_path_must_not_exist(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            (root/DENIED_PATH).write_text("fixture")
            with self.assertRaises(ValueError):ScopeFeedback(root)

    def test_explicit_subscription_research_profile_keeps_strict_default(self):
        from repository_relay import RepositoryBudget, repository_server
        from reviewer_telemetry import Recorder
        from network_deadline import NetworkDeadlines
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)/"repo";root.mkdir()
            custody=Path(directory)/"custody";custody.mkdir(mode=0o700)
            budget=RepositoryBudget(Recorder(),output_cap=65536,provider="nanogpt")
            args=dict(mock_port=None,repo=root,deadlines=NetworkDeadlines(120,1800,1920))
            server=repository_server(budget,custody,**args)
            try:self.assertIsNone(server.scope_feedback)
            finally:server.server_close()
            server=repository_server(budget,custody,scope_feedback=True,**args)
            try:self.assertEqual(server.scope_feedback.root,root.resolve())
            finally:server.server_close()
            other=RepositoryBudget(Recorder(),output_cap=65536,estimated_usd_limit=.01)
            with self.assertRaises(ValueError):
                repository_server(other,custody,scope_feedback=True,**args)
