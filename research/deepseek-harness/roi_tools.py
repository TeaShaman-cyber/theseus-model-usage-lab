"""Third paired arm: existing graph context plus optional native MCP tools."""
import hashlib
import http.client
import http.server
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

from cpu_transport import CPUHandler
from live import Budget as BaseBudget, unique_fields
from mandatory_context import require_context
from native_comparison import collect_proposals
from roi_stdio import prepare_db, query_evidence, validate_args, GUIDANCE, NAMES
from roi_transfer import GRAMMAR, PATCHES, SOURCE_SHA256, prompts, score
from reviewer_telemetry import tool_facts, native_completed
from smoke import MODEL
from workspace_keyless import native_workspace, check_instructions, result_rows, PREFIX

LIMIT=3
CAP=128
ROOT=Path(__file__).resolve().parent


def task(role):
    return prompts(role)[1]+'\nYou may optionally use the available read-only evidence tools before returning the requested JSON array. Return only that array when finished.'


def wire_payload(native, turn):
    b=json.loads(native)
    payload={'model':'local-review-cpu','messages':b['messages'],'stream':True,
             'stream_options':{'include_usage':True},'max_tokens':CAP,'temperature':0,
             'seed':7,'cache_prompt':False}
    if turn<LIMIT:
        payload.update(tools=b['tools'],tool_choice='auto')
    else:
        payload['grammar']=GRAMMAR
    return json.dumps(payload).encode()


def validate_calls(events,turn):
    proposals=list(collect_proposals(events))
    if len(proposals)>2 or (turn>=LIMIT and proposals):
        raise ValueError('tool budget')
    calls=[]
    for name,args,cid in proposals:
        if name not in NAMES or not cid or any(c[2]==cid for c in calls):
            raise ValueError('unexpected tool or identity')
        data=json.loads(args,object_pairs_hook=unique_fields)
        validate_args(name.removeprefix(PREFIX),data)
        calls.append((name,data,cid))
    return calls


class Budget(BaseBudget):
    arm='roi-tools'
    failed=False
    def __init__(self,prompt,recorder,db):
        super().__init__(allowed_paths={},reasoning='off',observer=recorder)
        self.prompt=prompt;self.db=db;self.pending=[];self.verified=[];self.wire=[]
    def admit(self,body):
        with self.lock:
            names=[t['function']['name'] for t in body.get('tools',[])]
            if (self.failed or len(self.requests)>=LIMIT or body.get('model')!=MODEL
                    or body.get('stream') is not True or body.get('max_tokens')!=2048
                    or set(names)!=NAMES or len(names)!=len(NAMES)):
                raise ValueError('bounded tool arm rejected')
            require_context(body['messages'],self.prompt)
            if self.observer is not None:check_instructions(body['messages'],GUIDANCE)
            for name,args,cid in self.pending:
                actual=result_rows(body['messages'],cid)
                if actual!=query_evidence(self.db,name.removeprefix(PREFIX),args):
                    raise ValueError('tool result mismatch')
                self.verified.append({'name':name,'args':args,'id':cid,'rows':len(actual),
                                      'sha256':hashlib.sha256(json.dumps(actual,sort_keys=True).encode()).hexdigest()})
            self.pending=[]
            row={'provider':'local-cpu','model':'local-review-cpu','max_tokens':CAP,
                 'tools':sorted(names) if len(self.requests)+1<LIMIT else [],'http':None,'finish':None,'usage':None}
            self.requests.append(row)
            return row


class Handler(CPUHandler):
    def provider_connection(self):
        return http.client.HTTPConnection('127.0.0.1',18080,timeout=90)
    def provider_payload(self,native):
        budget=self.server.budget
        wire=wire_payload(native,len(budget.requests))
        budget.wire.append({'request_sha256':hashlib.sha256(wire).hexdigest(),'request':json.loads(wire)})
        return wire
    def deliver_stream(self,response,stream):
        buffered,events=super().deliver_stream(response,stream)
        raw=b''.join(buffered)
        self.server.budget.wire[-1].update(response_sha256=hashlib.sha256(raw).hexdigest(),
                                          response=raw.decode())
        return buffered,events
    def validate_response_proposals(self,events):
        b=self.server.budget
        b.pending=validate_calls(events,len(b.requests))


def final_content(wire):
    if not wire or not wire[-1].get("response"):
        return None
    lines=wire[-1]["response"].splitlines()
    return "".join((c.get("delta") or {}).get("content") or "" for line in lines if line.startswith("data: ") and line!="data: [DONE]" for c in json.loads(line[6:]).get("choices",[]))


def run(binary,role,*,handler=Handler):
    prompt=task(role);holder={};start=time.monotonic()
    def prepare(root):
        for name in ('evidence_workspace.py','workspace_stdio.py','roi_stdio.py'):
            shutil.copyfile(ROOT/name,root/name)
        db=root/'evidence.db';prepare_db(db,role)
        return db,root/'roi_stdio.py'
    def factory(_,recorder,db):
        server=http.server.HTTPServer(('127.0.0.1',0),handler)
        server.budget=Budget(prompt,recorder,db);server.fixture_repo=None;server.provider_key='loopback-only'
        holder['budget']=server.budget;holder['recorder']=recorder
        return server
    error=None;unchanged=False
    try:
        proc,rec,unchanged=native_workspace(binary,None,prepare,prompt,server_factory=factory,timeout=280)
        error=None if proc.returncode==0 else 'native_exit'
    except (ValueError,OSError,subprocess.SubprocessError) as exc:
        error=type(exc).__name__
    if not holder:
        raise ValueError('tool session did not start')
    b=holder['budget'];rec=holder['recorder'];facts=tool_facts(rec.events,rec.calls)
    final=rec.events[-1][1] if rec.events else {}
    raw=final.get('text','');raw=raw if isinstance(raw,str) else ''
    finish=b.requests[-1].get('finish') if b.requests else None
    verified=len(b.verified)==facts['tool_results']
    exact=final_content(b.wire)==raw
    complete=(exact and not error and unchanged and not b.failed and not b.pending and verified and facts['correlated']
              and bool(b.requests) and all(r.get('stream_done') and r.get('downstream_delivery')=='WRITTEN' for r in b.requests)
              and finish=='stop' and native_completed(rec.events,rec.exit_code,True))
    return {'role':role,'arm':'tools','source_sha256':SOURCE_SHA256,'prompt_sha256':hashlib.sha256(prompt.encode()).hexdigest(),
            'requests':b.requests,'request_count':len(b.requests),'raw':raw,'error':error,'db_unchanged':unchanged,
            'transport_complete':bool(complete),'provider_to_native_exact':exact,'tool_facts':facts,'verified_results':b.verified,'pending':b.pending,
            'events':rec.events,'wire':b.wire,'seconds':round(time.monotonic()-start,3),
            'score':score(role,raw,finish,complete)}


def main(binary):
    rows=[]
    for role in PATCHES:
        rows.append(run(binary,role))
        Path('roi-tools.json').write_text(json.dumps({'rows':rows},sort_keys=True,indent=2)+'\n')
        print(role,rows[-1]['tool_facts'],rows[-1]['score']['detected'],flush=True)
    return len(rows)==4


if __name__=='__main__':
    raise SystemExit(0 if main(sys.argv[1]) else 1)
