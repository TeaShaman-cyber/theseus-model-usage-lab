"""Fixed two-turn synthetic typing experiment, direct NIM API (no tools)."""
from contextlib import ExitStack
import hashlib
import http.client
import json
import os
from pathlib import Path
import sys
import time

from cpu_transport import NIM_LIGHTNING_MODEL, NIM_CAP
from dispatch_identity import PacketDispatch
from nemotron_history import project_history, initial_messages, followup_messages, score_followup
from network_deadline import NetworkDeadlines, ResponseWindow, DeadlineReader, DeadlineExpired
from response_journal import ResponseJournal
from stream_evidence import StreamEvidence, read_sse
from synthetic_receipt_review import score
from wire_debug import WireDebug, MAX_RESPONSE

HOST = 'nvidi-nim.int.exe.xyz'
PATH = '/v1/chat/completions'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def payload(messages, *, output_cap=NIM_CAP, thinking_budget=None, unrestricted_reasoning=False):
    if type(output_cap) is not int or output_cap <= 0:
        raise ValueError('positive integer output cap required')
    body={'model':NIM_LIGHTNING_MODEL,'messages':project_history(messages),
                       'stream':True,'stream_options':{'include_usage':True},
                       'max_tokens':output_cap,'temperature':1,'top_p':.95,
                       'chat_template_kwargs':{'enable_thinking':True},
                       'response_format':{'type':'json_object'}}
    if unrestricted_reasoning:
        if thinking_budget is not None:
            raise ValueError('conflicting reasoning controls')
        body['reasoning_budget']=-1
    if thinking_budget is not None:
        if type(thinking_budget) is not int or not 0 < thinking_budget < output_cap:
            raise ValueError('thinking budget must leave final answer space')
        body['thinking_token_budget']=thinking_budget
    return json.dumps(body).encode()


def save_stop(row,journal,events,wire):
    if row.get('stream_done') is True and row.get('finish')=='stop':
        row['capture_sha256']=journal.save(row,events,wire)


def read_events(response,evidence):
    return [event for _,event in read_sse(response,evidence,max_stream=MAX_RESPONSE) if event is not None]


def exchange(folder, messages, *, output_cap=NIM_CAP, thinking_budget=None, unrestricted_reasoning=False, deadlines=None):
    folder.mkdir(mode=0o700)
    wire = payload(messages,output_cap=output_cap,thinking_budget=thinking_budget,unrestricted_reasoning=unrestricted_reasoning)
    row = {'model':NIM_LIGHTNING_MODEL,'tools':[],'http':None,'finish':None}
    evidence = StreamEvidence(row)
    start = time.monotonic()
    with ExitStack() as stack:
        fd = os.open(folder,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        stack.callback(os.close,fd)
        debug = WireDebug(fd)
        journal = ResponseJournal(fd,digest(wire))
        conn = http.client.HTTPSConnection(HOST,timeout=45)
        stack.callback(conn.close)
        debug.start(wire,wire)
        try:
            PacketDispatch(fd,digest(wire)).reserve(journal,conn,PATH,wire,row)
            window = ResponseWindow(deadlines or NetworkDeadlines(120,150,175))
            conn.request('POST',PATH,body=wire,headers={'Content-Type':'application/json','Accept':'text/event-stream'})
            response = window.headers(conn,stack)
            row['http'] = response.status
            debug.response_headers(response)
            with window.body() as check:
                if response.status != 200 or 'text/event-stream' not in response.getheader('Content-Type',''):
                    debug.error_body(response)
                    raise ValueError('provider response rejected')
                events = read_events(DeadlineReader(debug.wrap(response),check),evidence)
            row['stream_done'] = evidence.done
            save_stop(row,journal,events,wire)
        except (ValueError,TypeError,KeyError,OSError,http.client.HTTPException) as exc:
            row['transport_error'] = True
            row['transport_error_class'] = type(exc).__name__
            if isinstance(exc,DeadlineExpired):
                row['network_timeout_kind'] = exc.kind
        finally:
            row['stream_done'] = evidence.done
            row['outcome'] = evidence.outcome()
            row['seconds'] = round(time.monotonic()-start,3)
            debug.finish(row)
    row['passed'] = bool(row.get('capture_sha256') and row['outcome']=='stop' and not row.get('transport_error'))
    (folder/'result.json').write_text(json.dumps(row,sort_keys=True,indent=2)+'\n')
    return row


def run(root):
    root.mkdir(mode=0o700)
    messages = initial_messages()
    first = exchange(root/'turn-1',messages)
    rows = [first]
    if first['passed']:
        answer = json.loads((root/'turn-1/provider-final.json').read_bytes())['final_content']
        first['quality'] = score('receipt-old',answer)
        second = exchange(root/'turn-2',followup_messages(messages,{'role':'assistant','content':answer}))
        if second['passed']:
            raw = json.loads((root/'turn-2/provider-final.json').read_bytes())['final_content']
            second['quality'] = {'correct':score_followup(raw)}
        rows.append(second)
    result = {'rows':rows,'passed':len(rows)==2 and all(r['passed'] and r.get('quality',{}).get('correct') for r in rows)}
    (root/'result.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    return result


if __name__ == '__main__':
    os.umask(0o077)
    result = run(Path(sys.argv[1]))
    print(json.dumps(result,sort_keys=True),flush=True)
    raise SystemExit(0 if result['passed'] else 1)
