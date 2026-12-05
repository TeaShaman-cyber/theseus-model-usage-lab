"""Verify native MCP instructions and historical packet on the outgoing wire."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import time

from historical_impact import GUIDANCE, PIN, materialize
from reviewer_telemetry import project
from smoke import MODEL
from workspace_keyless import check_instructions, native_workspace, result_rows

ROOT=Path(__file__).resolve().parent
PACKET=ROOT.parent/'runs/20261130-reviewer-symbol-context/input.json'
NAME='mcp__evidence__impact'
MARKER='{"status":"HISTORICAL_IMPACT_OK"}'
TASK='Review the selected historical Python verifier for correctness. Report concrete findings and missing evidence.'


class HistoricalMock:
    def __init__(self):
        self.count=0
        self.errors=[]
        self.receipt=None

    def next(self,body):
        check_instructions(body['messages'],GUIDANCE)
        if body.get('model')!=MODEL or {t['function']['name'] for t in body.get('tools',[])}!={NAME}:
            raise ValueError('unexpected tool surface')
        self.count+=1
        if self.count==1:
            return {'tool_calls':[{'index':0,'id':'historical_impact_1','type':'function',
                    'function':{'name':NAME,'arguments':'{}'}}]},'tool_calls'
        if self.count!=2:
            raise ValueError('request budget')
        result,=result_rows(body['messages'],'historical_impact_1')
        raw=json.dumps(result,sort_keys=True,separators=(',',':'),ensure_ascii=False)+'\n'
        if hashlib.sha256(raw.encode()).hexdigest()!=PIN:
            raise ValueError('packet changed on model wire')
        self.receipt={'packet_sha256':PIN,'packet_bytes':len(raw.encode()),'segments':len(result['segments']),
                      'completeness':result['completeness'],'qa_coverage':result['qa_coverage']}
        return {'content':MARKER},'stop'


def run(binary):
    mock=HistoricalMock()
    def prepare(root):
        for name in ('evidence_workspace.py','workspace_stdio.py','historical_impact.py'):
            shutil.copyfile(ROOT/name,root/name)
        db=root/'packet.db'
        materialize(db,PACKET);db.chmod(0o444)
        return db,root/'historical_impact.py'
    proc,recorder,unchanged=native_workspace(binary,mock,prepare,TASK)
    final=recorder.events[-1][1] if recorder.events else {}
    valid=(proc.returncode==0 and not mock.errors and mock.count==2 and unchanged
           and final.get('type')=='final' and final.get('text')==MARKER)
    _,facts=project(recorder.events,recorder.calls,recorder.start,time.time_ns(),proc.returncode,
                    valid,'a'*40,mode='bounded',mock=True)
    if not(valid and facts['completed'] and facts['correlated'] and facts['tool_results']==1):
        print('diagnostic',proc.returncode,mock.count,mock.errors,proc.stderr[-1200:],file=sys.stderr)
        raise ValueError('native historical packet failed')
    return {'mock':True,'instructions_sha256':hashlib.sha256(GUIDANCE.encode()).hexdigest(),
            'instructions_bytes':len(GUIDANCE.encode()),'instruction_wire_checks':mock.count,
            'db_unchanged':unchanged,'facts':facts,'packet':mock.receipt}

if __name__=='__main__':
    print(json.dumps(run(str(Path(sys.argv[1]).resolve())),sort_keys=True))
