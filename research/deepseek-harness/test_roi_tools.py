import json
import tempfile
import unittest
from pathlib import Path
from roi_stdio import prepare_db, query_evidence, NAMES
from roi_tools import Budget, wire_payload, validate_calls, task, LIMIT
from roi_transfer import ORIGINAL, GRAMMAR, evidence
from smoke import MODEL
from workspace_keyless import PREFIX

class ToolTransferTests(unittest.TestCase):
    def test_exact_pinned_source_and_impact_readonly(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/'e.db';prepare_db(db,'guard-type');before=db.read_bytes()
            self.assertEqual(query_evidence(db,'impact',{}),json.loads(json.dumps([evidence('guard-type')])))
            self.assertEqual(query_evidence(db,'read',{'start':1,'end':2})[0]['text'],ORIGINAL.splitlines()[0])
            for name,args in [('impact',{'path':'x'}),('read',{'start':1,'end':99}),('sql',{})]:
                with self.assertRaises(ValueError):query_evidence(db,name,args)
            self.assertEqual(db.read_bytes(),before)
    def test_bounded_autonomy_not_forced(self):
        body={'model':MODEL,'stream':True,'max_tokens':2048,'messages':[{'role':'user','content':'fixture'}], 'thinking':{'type':'disabled'}, 'tools':[{'function':{'name':n}} for n in sorted(NAMES)]}
        p=json.loads(wire_payload(json.dumps(body).encode(),1))
        self.assertEqual(p['tool_choice'],'auto');self.assertNotIn('grammar',p);self.assertEqual(p['max_tokens'],128)
        p=json.loads(wire_payload(json.dumps(body).encode(),LIMIT))
        self.assertNotIn('tools',p);self.assertEqual(p['grammar'],GRAMMAR)
        self.assertEqual(p['seed'],7)
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/'e.db';prepare_db(db,'guard-type')
            b=Budget('fixture',None,db)
            b.admit(body);b.admit(body);b.admit(body)
            with self.assertRaises(ValueError):b.admit(body)
    def test_exact_tool_policy(self):
        def ev(name,args):return [{'choices':[{'delta':{'tool_calls':[{'index':0,'id':'c','function':{'name':name,'arguments':json.dumps(args)}}]}}]}]
        self.assertEqual(validate_calls(ev(PREFIX+'impact',{}),1),[(PREFIX+'impact',{},'c')])
        for name,args in [('bash',{}),(PREFIX+'impact',{'bad':1}),(PREFIX+'read',{'start':0,'end':1})]:
            with self.assertRaises(ValueError):validate_calls(ev(name,args),1)
        with self.assertRaises(ValueError):validate_calls(ev(PREFIX+'impact',{}),LIMIT)
    def test_same_context_and_task(self):
        from roi_transfer import prompts
        self.assertTrue(task('conflict').startswith(prompts('conflict')[1]))
