"""Fixed synthetic arithmetic/typing calibration across documented NIM profiles.
No external tools, arbitrary source ingestion, or paid model calls.
"""
from contextlib import ExitStack
import hashlib
import http.client
import json
import os
from pathlib import Path
import sys
import time

from synthetic_receipt_review import CASES, prompt, source, score
from history_probe import HOST, PATH, read_events, save_stop
from network_deadline import NetworkDeadlines, ResponseWindow, DeadlineReader, DeadlineExpired
from stream_evidence import StreamEvidence
from wire_debug import WireDebug
from response_journal import ResponseJournal
from dispatch_identity import PacketDispatch

PROFILES = {
    'lightning': {'model':'nvidia/nemotron-3.5-lightning-30b-a3b','max_tokens':32768,'chat_template_kwargs':{'enable_thinking':True},'reasoning_budget':-1},
    'ultra': {'model':'nvidia/nemotron-3-ultra-550b-a55b','max_tokens':32768,'chat_template_kwargs':{'enable_thinking':True}},
    'super': {'model':'nvidia/nemotron-3.5-super-vl-120b-a12b','max_tokens':131072,'reasoning_effort':'high'},
    'bolt': {'model':'nvidia/nemotron-3.5-bolt-e4b','max_tokens':65536,'chat_template_kwargs':{'enable_thinking':True},'skip_special_tokens':False},
}


def wire(model,case):
    return json.dumps({**PROFILES[model], 'messages':[{'role':'user','content':prompt(case)}],
                       'stream':True,'stream_options':{'include_usage':True},'temperature':1,'top_p':.95}).encode()


def text_prompt(case):
    """Render the same pinned numbered evidence as literal multiline text."""
    from cpu_quality import prompt_for
    task=prompt_for(case,'numbered')
    prefix,encoded=task.rstrip('\n').rsplit('\n',1)
    view=json.loads(encoded)
    segment=view['segments'][0]
    metadata=''.join(f'{key}: {view[key]}\n' for key in ('target','completeness','qa_coverage'))
    metadata+='segments:\n'+''.join(f'{key}: {segment[key]}\n' for key in ('path','source_sha256','start','end'))
    return prefix+'\n'+metadata+'numbered_text:\n'+segment['numbered_text']


def full_wire(model,case,baseline_wire,*,minimal=False,representation="numbered-json",json_mode=True,producer_evidence=False):
    """Only the pinned full receipt-verifier cases; no arbitrary review input."""
    from quality_pair import plan, replay_messages
    from cpu_quality import prompt_for
    pin=next((r for r in plan() if r['case']==case),None)
    if pin is None:
        raise ValueError('unknown pinned full case')
    messages=replay_messages(baseline_wire,pin)
    if representation not in ('numbered-json','numbered-text') or type(json_mode) is not bool:
        raise ValueError('invalid presentation control')
    if not minimal and (representation!='numbered-json' or not json_mode):
        raise ValueError('presentation controls require isolated task')
    if minimal:
        task=text_prompt(case) if representation=='numbered-text' else prompt_for(case,'numbered')
        messages=[{'role':'user','content':task}]
    if producer_evidence:
        if not minimal or representation!='numbered-text' or not json_mode:
            raise ValueError('producer contrast requires literal JSON-output arm')
        from producer_context import receipt_appendix
        messages=[{'role':'user','content':task+receipt_appendix(producer_evidence)}]
    body=json.loads(baseline_wire)
    for key in ('model','max_tokens','chat_template_kwargs','reasoning_budget','thinking_token_budget','reasoning_effort'):
        body.pop(key,None)
    if not json_mode:
        del body['response_format']
    return json.dumps({**body,**PROFILES[model],'messages':messages}).encode()


def estimate(input_tokens,cached_tokens,output_tokens):
    """Published promotional rate sensitivity, not an actual debit."""
    if not all(type(v) is int and v>=0 for v in (input_tokens,cached_tokens,output_tokens)) or cached_tokens>input_tokens:
        raise ValueError('invalid usage')
    return ((input_tokens-cached_tokens)*.098+cached_tokens*.003+output_tokens*.294)/1000000


def exchange(folder, model, case, *, baseline_wire=None, minimal=False, representation="numbered-json", json_mode=True, producer_evidence=False):
    from producer_context import MEAN_CASES, mean_wire, mean_source, mean_prompt
    if case.startswith('numerical:'):
        if (baseline_wire is not None or minimal or not json_mode or producer_evidence
                or model not in ('super', 'lightning')):
            raise ValueError('fixed numerical fixture settings')
        from numerical_pairs import packet as numerical_packet, prompt as numerical_prompt, wire as numerical_wire
        from cpu_quality import assess
        numerical_case=case.split(':',1)[1]
        payload=numerical_wire(model,numerical_case,representation)
        case_source=numerical_packet(numerical_case)['segments'][0]['text']
        task=numerical_prompt(numerical_case,representation)
        evaluate=lambda raw:assess(raw,case_source,True)
    elif case.startswith('numerical-schema:'):
        if (baseline_wire is not None or minimal or not json_mode or producer_evidence
                or model not in ('super','lightning') or representation!='numbered-text'):
            raise ValueError('fixed schema calibration settings')
        from numerical_pairs import packet as numerical_packet
        from cpu_schema_calibration import task as schema_task
        from nim_schema_calibration import wire as schema_wire
        from cpu_quality import assess
        _,arm,numerical_case=case.split(':')
        payload=schema_wire(model,numerical_case,arm)
        case_source=numerical_packet(numerical_case)['segments'][0]['text']
        task=schema_task(numerical_case,arm)
        evaluate=lambda raw:assess(raw,case_source,True)
    elif case.startswith('glm-schema:'):
        if (baseline_wire is not None or minimal or not json_mode or producer_evidence
                or model!='glm-flash' or representation!='numbered-text'):
            raise ValueError('fixed GLM calibration settings')
        from numerical_pairs import packet as numerical_packet
        from cpu_schema_calibration import task as schema_task
        from glm_schema_calibration import wire as schema_wire
        from cpu_quality import assess
        _,arm,numerical_case=case.split(':')
        payload=schema_wire(numerical_case,arm)
        case_source=numerical_packet(numerical_case)['segments'][0]['text']
        task=schema_task(numerical_case,arm)
        evaluate=lambda raw:assess(raw,case_source,True)
    elif case.startswith('crux-output:'):
        if (baseline_wire is not None or minimal or not json_mode or producer_evidence
                or model not in ('super','lightning') or representation!='numbered-text'):
            raise ValueError('fixed CRUXEval task settings')
        from cruxeval_nim import wire as crux_wire, source as crux_source, evaluate as crux_evaluate
        from cruxeval_cpu import prompt as crux_prompt
        crux_case=case.split(':',1)[1]
        payload=crux_wire(model,crux_case)
        case_source,task=crux_source(crux_case),crux_prompt(crux_case)
        evaluate=lambda raw:crux_evaluate({'case':crux_case},raw)
    elif case.startswith('quix-review:'):
        if (baseline_wire is not None or minimal or not json_mode or producer_evidence
                or model not in ('super','lightning') or representation!='numbered-text'):
            raise ValueError('fixed educational review settings')
        from quixbugs_review import wire as quix_wire, source as quix_source, prompt as quix_prompt, evaluate as quix_evaluate
        quix_case=case.split(':',1)[1]
        payload=quix_wire(model,quix_case)
        case_source,task=quix_source(quix_case),quix_prompt(quix_case)
        evaluate=lambda raw:quix_evaluate({'case':quix_case},raw)
    elif case.startswith('fresh-math:'):
        if (baseline_wire is not None or minimal or not json_mode or producer_evidence
                or model not in ('super','lightning') or representation!='numbered-text'):
            raise ValueError('fixed educational review settings')
        from fresh_math_review import wire as fresh_wire, source as fresh_source, prompt as fresh_prompt, evaluate as fresh_evaluate
        fresh_case=case.split(':',1)[1]
        payload=fresh_wire(model,fresh_case)
        case_source,task=fresh_source(fresh_case),fresh_prompt(fresh_case)
        evaluate=lambda raw:fresh_evaluate({'case':fresh_case},raw)
    elif case.startswith('round4-math:'):
        if (baseline_wire is not None or minimal or not json_mode or producer_evidence
                or model not in ('super','lightning') or representation!='numbered-text'):
            raise ValueError('fixed educational review settings')
        from round4_math import wire as round4_wire, source as round4_source, prompt as round4_prompt, evaluate as round4_evaluate
        round4_case=case.split(':',1)[1]
        payload=round4_wire(model,round4_case)
        case_source,task=round4_source(round4_case),round4_prompt(round4_case)
        evaluate=lambda raw:round4_evaluate({'case':round4_case},raw)
    elif case.startswith('round5-math:'):
        if (baseline_wire is not None or minimal or not json_mode or producer_evidence
                or model not in ('super','lightning') or representation!='numbered-text'):
            raise ValueError('fixed educational review settings')
        from round5_math import wire as round5_wire, source as round5_source, prompt as round5_prompt, evaluate as round5_evaluate
        round5_case=case.split(':',1)[1]
        payload=round5_wire(model,round5_case)
        case_source,task=round5_source(round5_case),round5_prompt(round5_case)
        evaluate=lambda raw:round5_evaluate({'case':round5_case},raw)
    elif case.startswith('openrca:'):
        if baseline_wire is not None or minimal or representation!='numbered-json' or not json_mode or producer_evidence:
            raise ValueError('fixed comprehension fixture settings')
        from openrca_comprehension import benchmark_wire, benchmark_source, benchmark_task, benchmark_score
        payload=benchmark_wire(model,case)
        case_source,task=benchmark_source(case),benchmark_task(case)
        evaluate=lambda raw:benchmark_score(case,raw)
    elif case in MEAN_CASES:
        if baseline_wire is not None or minimal or representation!='numbered-json' or not json_mode:
            raise ValueError('fixed mean fixture settings')
        from cpu_quality import assess
        payload=mean_wire(model,case,producer_evidence)
        case_source,task=mean_source(case),mean_prompt(case,producer_evidence)
        evaluate=lambda raw:assess(raw,case_source,True)
    elif baseline_wire is None:
        if minimal or representation!='numbered-json' or not json_mode or producer_evidence:
            raise ValueError('presentation controls require pinned full baseline')
        payload=wire(model,case)
        case_source,task=source(case),prompt(case)
        evaluate=lambda raw:score(case,raw)
    else:
        from packet import source as full_source
        from cpu_quality import prompt_for
        from quality_pair import evaluate as full_evaluate
        payload=full_wire(model,case,baseline_wire,minimal=minimal,representation=representation,json_mode=json_mode,producer_evidence=producer_evidence)
        case_source=full_source(case)
        task=text_prompt(case) if representation=='numbered-text' else prompt_for(case,'numbered')
        if producer_evidence:
            from producer_context import receipt_appendix
            task+=receipt_appendix(producer_evidence)
        evaluate=lambda raw:full_evaluate(case,raw,True)
    sha=lambda data:hashlib.sha256(data).hexdigest()
    row={'model':json.loads(payload)['model'],'case':case,'tools':[],'http':None,'finish':None,'source_sha256':sha(case_source.encode()),'prompt_sha256':sha(task.encode())}
    evidence=StreamEvidence(row);start=time.monotonic()
    folder.mkdir(mode=0o700)
    with ExitStack() as stack:
        fd=os.open(folder,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW);stack.callback(os.close,fd)
        debug=WireDebug(fd);journal=ResponseJournal(fd,sha(payload));conn=http.client.HTTPSConnection(HOST,timeout=120);stack.callback(conn.close)
        debug.start(payload,payload)
        try:
            PacketDispatch(fd,sha(payload)).reserve(journal,conn,PATH,payload,row)
            window=ResponseWindow(NetworkDeadlines(120,3600,3720))
            conn.request('POST',PATH,body=payload,headers={'Content-Type':'application/json','Accept':'text/event-stream'})
            response=window.headers(conn,stack);row['http']=response.status;debug.response_headers(response)
            with window.body() as check:
                if response.status!=200 or 'text/event-stream' not in response.getheader('Content-Type',''):
                    debug.error_body(response);raise ValueError('provider response rejected')
                events=read_events(DeadlineReader(debug.wrap(response),check),evidence)
            row['stream_done']=evidence.done
            save_stop(row,journal,events,payload)
        except (ValueError,TypeError,KeyError,OSError,http.client.HTTPException) as exc:
            row.update(transport_error=True,transport_error_class=type(exc).__name__)
            if isinstance(exc,DeadlineExpired): row['network_timeout_kind']=exc.kind
        finally:
            row.update(stream_done=evidence.done,outcome=evidence.outcome(),seconds=round(time.monotonic()-start,3));debug.finish(row)
    row['completed']=bool(row.get('capture_sha256') and row['outcome']=='stop' and not row.get('transport_error'))
    row['quality']=evaluate(json.loads((folder/'provider-final.json').read_bytes())['final_content']) if row['completed'] else None
    (folder/'result.json').write_text(json.dumps(row,sort_keys=True,indent=2)+'\n')
    return row


def run(root,model):
    root.mkdir(mode=0o700);rows=[]
    for case in CASES:
        row=exchange(root/case,model,case);rows.append(row)
        (root/'result.json').write_text(json.dumps({'rows':rows},sort_keys=True,indent=2)+'\n')
        print(json.dumps(row,sort_keys=True),flush=True)
        if row['http']!=200: break
    return rows

if __name__=='__main__':
    os.umask(0o077);run(Path(sys.argv[1]),sys.argv[2])
