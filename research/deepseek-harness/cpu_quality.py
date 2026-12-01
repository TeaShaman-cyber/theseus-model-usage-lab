"""Paired public-source CPU reviewer pilot, separate transport, format and semantics."""
import hashlib
import http.server
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import time

from anchor_evidence import numbered_prompt
from cpu_transport import CPUHandler, verify_capture
from historical import agent, plain
from live import Budget
from mandatory_context import accept_review, require_context
from packet import source
from response_journal import ResponseJournal
from reviewer_telemetry import Recorder
from wire_debug import WireDebug

ROOT = Path(__file__).resolve().parent
RUBRIC = (ROOT.parent / 'runs/20261201-reviewer-rubric-live/protocol.txt').read_text()
CONTRACT = ('Contract: this Python receipt verifier aggregates daily JSON evidence, preserves '
            'metric-arm parity, validates numeric measurements and receipt integrity, and '
            'rejects malformed evidence before certification. Run under normal Python, not -O. '
            'The batch constants and digest helper are trusted. Scope is this file only.\n')
CAP = 768
MODEL = "local-review-cpu"


def arms():
    return [('a','direct'),('b','native'),('a','numbered'),
            ('b','direct'),('a','native'),('b','numbered')]


def context(code):
    return {'target':'verify_trace.py','completeness':'UNKNOWN','qa_coverage':'UNKNOWN',
            'segments':[{'path':'verify_trace.py','start':1,'end':len(code.splitlines()),
                         'source_sha256':hashlib.sha256(code.encode()).hexdigest(),'text':code}]}


def prompt_for(case, arm):
    c = context(source(case))
    protocol = CONTRACT + RUBRIC
    if arm == 'numbered':
        return numbered_prompt(c, protocol)
    return protocol + json.dumps(c,sort_keys=True,separators=(',',':'),ensure_ascii=False)+'\n'


def wire_payload(native):
    x=json.loads(native)
    if x.get('tools') or not isinstance(x.get('messages'),list):
        raise ValueError('CPU pilot expects no tools')
    return json.dumps({'model':MODEL,'messages':x['messages'],'stream':True,
                       'stream_options':{'include_usage':True},'max_tokens':CAP,
                       'temperature':0,'seed':42}).encode()


class QualityHandler(CPUHandler):
    def provider_payload(self, native):
        return wire_payload(native)


class QualityBudget(Budget):
    arm='packet'
    failed=False
    def __init__(self,prompt,recorder):
        super().__init__(plain=True,allowed_paths={},reasoning='off',observer=recorder)
        self.prompt=prompt
    def admit(self, body):
        require_context(body['messages'],self.prompt)
        row=super().admit(body)
        row.update(provider='local-cpu',model=MODEL)
        return row


def assess(raw,code,complete):
    if not complete:
        return {'accepted':False,'rejection':'incomplete','verdict':None}
    try:
        review=accept_review(raw,context(code),delivered=True)
    except (ValueError,TypeError,KeyError) as exc:
        return {'accepted':False,'rejection':getattr(exc,'code',type(exc).__name__),'verdict':None}
    return {'accepted':True,'rejection':None,'verdict':review['verdict'],'review':review}


def capture_summary(p, row, raw):
    wire=(p/'provider-response.sse').read_bytes()
    t=json.loads((p/'wire-terminal.json').read_text())
    req=(p/'provider-request.json').read_bytes()
    body=json.loads(req)
    parts=[(c.get('delta') or {}).get('content') or '' for l in wire.splitlines()
           if l.startswith(b'data: ') and l!=b'data: [DONE]'
           for c in json.loads(l[6:]).get('choices',[])]
    result={'raw':''.join(parts),'wire_sha256':hashlib.sha256(wire).hexdigest(),
            'wire_bytes':len(wire),'wire_exact':hashlib.sha256(wire).hexdigest()==t['response_sha256'] and len(wire)==t['bytes'],
            'request_sha256':hashlib.sha256(req).hexdigest(),
            'controls':{k:body[k] for k in ('model','max_tokens','temperature','seed','stream')},
            'message_roles':[m['role'] for m in body['messages']],
            'message_chars':[len(str(m.get('content',''))) for m in body['messages']]}
    if row.get('capture_status')=='SAVED':
        result.update(verify_capture(p,row,raw))
    return result


def run_prompt(binary,prompt,arm,handler=QualityHandler):
    trace={};recorder=Recorder()
    budget=QualityBudget(prompt,recorder)
    with tempfile.TemporaryDirectory(prefix='dsh-cpu-quality-') as d:
        p=Path(d);fd=os.open(d,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        server=http.server.HTTPServer(('127.0.0.1',0),handler)
        server.budget=budget;server.fixture_repo=None;server.provider_key='loopback-only'
        pin=hashlib.sha256(prompt.encode()).hexdigest()
        server.response_journal=ResponseJournal(fd,pin);server.wire_debug=WireDebug(fd)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        start=time.monotonic();error=None;raw='';reads=[]
        try:
            if arm=='direct':
                raw,reads=plain(server.server_port,'','',prompt=prompt)
            else:
                raw,reads=agent(binary,server.server_port,'','',trace,packet=prompt,observer=recorder)
        except (ValueError,OSError) as exc:
            error=type(exc).__name__
        finally:
            server.shutdown();server.server_close();thread.join(3);os.close(fd)
        row=budget.requests[0] if len(budget.requests)==1 else {}
        captured=capture_summary(p,row,raw) if row.get('wire_capture_status')=='SAVED' else {}
        complete=(not error and not budget.failed and not reads and not trace.get('events')
                  and len(budget.requests)==1 and row.get('finish')=='stop' and row.get('stream_done') is True
                  and captured.get('wire_exact') is True and captured.get('provider_to_native_exact') is True)
        result={'arm':arm,'prompt_sha256':pin,
                'request_count':len(budget.requests),'request':row,'trace':trace,'error':error,
                'seconds':round(time.monotonic()-start,3),'transport_complete':bool(complete),**captured}
        return result


def run_case(binary,case,arm):
    code=source(case)
    result=run_prompt(binary,prompt_for(case,arm),arm)
    result.update(case=case,source_sha256=hashlib.sha256(code.encode()).hexdigest())
    result.update(assess(result.get("raw", ""),code,result["transport_complete"]))
    return result


if __name__=='__main__':
    rows=[]
    for case,arm in arms():
        rows.append(run_case(sys.argv[1],case,arm))
        Path('quality.json').write_text(json.dumps({'rows':rows},sort_keys=True,indent=2)+'\n')
        print(case,arm,rows[-1]['transport_complete'],rows[-1]['accepted'],flush=True)
