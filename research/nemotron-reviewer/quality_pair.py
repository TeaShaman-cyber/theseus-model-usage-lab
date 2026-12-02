"""Frozen receipt-verifier calibration; no tools, exact prior numbered prompts."""
from dataclasses import replace
import hashlib
import http.server
import json
import os
from pathlib import Path
import sys
import threading
import time

from cpu_quality import prompt_for, assess
from cpu_transport import CPUBudget, transport_profile, verify_capture
from dispatch_identity import PacketDispatch
from historical import agent
from nemotron_profile import JSONReviewHandler
from network_deadline import NetworkDeadlines
from packet import source, PINS
from response_journal import ResponseJournal
from reviewer_telemetry import Recorder
from test_packet import witness
from wire_debug import WireDebug

ROOT=Path(__file__).resolve().parent.parent/'runs/20261201-reviewer-cpu-quality'


def digest(value):
    return hashlib.sha256(value).hexdigest()


def plan():
    baseline=json.loads((ROOT/'prompt-manifest.json').read_bytes())
    rows=[r for r in baseline if r['arm']=='numbered']
    if [r['case'] for r in rows]!=['a','b']:
        raise ValueError('unexpected calibration schedule')
    for r in rows:
        case=r['case']; prompt=prompt_for(case,'numbered').encode()
        if r['source_sha256']!=PINS[case] or r['prompt_sha256']!=digest(prompt) or r['prompt_bytes']!=len(prompt):
            raise ValueError('calibration pin mismatch')
    return rows


def witness_controls():
    rows=[]
    for case in ('a','b'):
        for value in (0,1.25,True,False):
            try:
                observed=witness(source(case),value); accepted=True
            except AssertionError:
                observed=None; accepted=False
            expected=not (case=='b' and type(value) is bool)
            if accepted!=expected or (accepted and observed!=value):
                raise ValueError('independent witness mismatch')
            rows.append({'case':case,'input':value,'accepted':accepted,'sum_seconds':observed})
    return rows


def evaluate(case,raw,complete):
    row=assess(raw,source(case),complete)
    row['target_anchor_present']=any(f['line']==59 for f in row.get('review',{}).get('findings',[]))
    return row


def run_case(binary,folder,pin):
    case=pin['case']; prompt=prompt_for(case,'numbered'); folder.mkdir(mode=0o700)
    profile=replace(transport_profile('nvidia-nim-lightning'),prompt=prompt)
    recorder=Recorder(); budget=CPUBudget(profile=profile,plain=True,allowed_paths={},reasoning=profile.reasoning,output_cap=profile.cap,observer=recorder)
    trace={}; raw=''; reads=[]; error=None; start=time.monotonic()
    fd=os.open(folder,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        server=http.server.HTTPServer(('127.0.0.1',0),JSONReviewHandler)
        server.budget=budget; server.fixture_repo=None; server.provider_key='loopback-only'
        server.network_deadlines=NetworkDeadlines(120,150,175)
        server.response_journal=ResponseJournal(fd,pin['prompt_sha256'])
        server.wire_debug=WireDebug(fd); server.packet_dispatch=PacketDispatch(fd,pin['prompt_sha256'])
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            raw,reads=agent(binary,server.server_port,'','',trace,packet=prompt,reasoning=profile.reasoning,output_cap=profile.cap,observer=recorder)
        except (ValueError,OSError) as exc:
            error=type(exc).__name__
        finally:
            server.shutdown();server.server_close();thread.join(3)
    finally:
        os.close(fd)
    request=budget.requests[0] if len(budget.requests)==1 else {}
    captured=verify_capture(folder,request,raw) if request.get('capture_status')=='SAVED' else {}
    complete=(not error and not budget.failed and not reads and not trace.get('events') and trace.get('exit')==0
              and trace.get('terminal_kind')=='completed' and len(budget.requests)==1 and request.get('http')==200
              and request.get('finish')=='stop' and request.get('stream_done') is True
              and request.get('downstream_delivery')=='WRITTEN'
              and all(captured.get(k) is True for k in ('wire_sha_matches','journal_sha_matches','request_sha_matches','final_sha_matches','provider_to_journal_exact','provider_to_native_exact')))
    result={**pin,'model':profile.model,'seconds':round(time.monotonic()-start,3),'request':request,'native':trace,'error':error,'transport_complete':bool(complete),**captured,**evaluate(case,raw,complete)}
    (folder/'result.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    return result


def run(root,binary):
    root.mkdir(mode=0o700); pins=plan(); controls=witness_controls(); rows=[]
    for pin in pins:
        row=run_case(binary,root/pin['case'],pin); rows.append(row)
        (root/'result.json').write_text(json.dumps({'witness':controls,'rows':rows},sort_keys=True,indent=2)+'\n')
        print(json.dumps(row,sort_keys=True),flush=True)
    return rows


def replay_messages(wire,pin):
    from history_probe import payload
    from mandatory_context import require_context
    body=json.loads(wire)
    messages=body['messages']
    if body!=json.loads(payload(messages)):
        raise ValueError('baseline wire controls changed')
    prompt=prompt_for(pin['case'],'numbered')
    if digest(prompt.encode())!=pin['prompt_sha256']:
        raise ValueError('prompt pin mismatch')
    require_context(messages,prompt)
    return messages


def replay_case(root,baseline,case, *, thinking_budget=None, unrestricted_reasoning=False):
    from history_probe import exchange,payload
    pin=next(r for r in plan() if r['case']==case)
    old_wire=(baseline/case/'provider-request.json').read_bytes()
    messages=replay_messages(old_wire,pin)
    target=root/case
    cap=32768 if unrestricted_reasoning else 16000
    clocks=NetworkDeadlines(120,900,1020) if unrestricted_reasoning else NetworkDeadlines(120,300,330)
    row=exchange(target,messages,output_cap=cap,thinking_budget=thinking_budget,unrestricted_reasoning=unrestricted_reasoning,deadlines=clocks)
    raw=''
    if row['passed']:
        raw=json.loads((target/'provider-final.json').read_bytes())['final_content']
    wire=(target/'provider-request.json').read_bytes()
    if wire!=payload(messages,output_cap=cap,thinking_budget=thinking_budget,unrestricted_reasoning=unrestricted_reasoning):
        raise ValueError('expanded wire mismatch')
    result={**pin,'baseline_wire_sha256':digest(old_wire),'wire_sha256':digest(wire),'route':'direct replay of native provider-facing messages','request':row,**evaluate(case,raw,row['passed'])}
    (target/'quality-result.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    return result

if __name__=='__main__':
    os.umask(0o077)
    rows=run(Path(sys.argv[1]),sys.argv[2])
    raise SystemExit(0 if all(r['transport_complete'] for r in rows) else 1)
