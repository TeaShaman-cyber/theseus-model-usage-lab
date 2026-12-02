"""One fixed function-call transcript, two explicit continuation variants."""
from contextlib import ExitStack
import http.client
import json
import os
from pathlib import Path
import sys
import time

from history_probe import HOST, PATH, digest
from cpu_transport import NIM_LIGHTNING_MODEL, NIM_CAP
from network_deadline import NetworkDeadlines, ResponseWindow, DeadlineReader, DeadlineExpired
from dispatch_identity import envelope
from response_journal import ResponseJournal, final_content
from stream_evidence import StreamEvidence, read_sse
from wire_debug import WireDebug
from tool_history import TASK, TOOL, assemble_call, continuation, score


def fixture_schema(native=False):
    if not native:
        return TOOL
    return {**TOOL,'function':{**TOOL['function'],'name':'mcp__fixture__fixture_value'}}


def reserve_fixture(debug,connection,wire,row, *, native=False):
    body=json.loads(wire)
    if body.get('model')!=NIM_LIGHTNING_MODEL or body.get('tools')!=[fixture_schema(native)]:
        raise ValueError('only the fixed arithmetic fixture is admitted')
    identity=digest(wire)
    record={'schema':1,'state':'RESERVED','logical_id':identity,
            **envelope(connection,PATH,wire,advertised_tools=True)}
    data=(json.dumps(record,sort_keys=True)+'\n').encode()
    debug.write_record('dispatch-reservation.json',data)
    row.update(dispatch_status='RESERVED',logical_id=identity,dispatch_sha256=digest(data))


def fixture_wire(messages,first, *, native=False):
    return json.dumps({'model':NIM_LIGHTNING_MODEL,'messages':messages,'tools':[fixture_schema(native)],
                       'tool_choice':'auto' if first else 'none','stream':True,
                       'stream_options':{'include_usage':True},'max_tokens':NIM_CAP,
                       'temperature':1,'top_p':.95,'chat_template_kwargs':{'enable_thinking':True}}).encode()


def exchange(folder,messages,first, *, native=False):
    folder.mkdir(mode=0o700)
    wire=fixture_wire(messages,first,native=native)
    row={'model':NIM_LIGHTNING_MODEL,'http':None,'finish':None,'tools':[fixture_schema(native)['function']['name']]}
    evidence=StreamEvidence(row);start=time.monotonic();message=None
    with ExitStack() as stack:
        fd=os.open(folder,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW);stack.callback(os.close,fd)
        debug=WireDebug(fd);journal=ResponseJournal(fd,digest(wire),advertised_tools=True)
        conn=http.client.HTTPSConnection(HOST,timeout=45);stack.callback(conn.close)
        debug.start(wire,wire)
        try:
            reserve_fixture(debug,conn,wire,row,native=native)
            window=ResponseWindow(NetworkDeadlines(120,150,175))
            conn.request('POST',PATH,body=wire,headers={'Content-Type':'application/json','Accept':'text/event-stream'})
            response=window.headers(conn,stack);row['http']=response.status;debug.response_headers(response)
            with window.body() as check:
                if response.status!=200 or 'text/event-stream' not in response.getheader('Content-Type',''):
                    debug.error_body(response);raise ValueError('provider response rejected')
                events=[event for _,event in read_sse(DeadlineReader(debug.wrap(response),check),evidence) if event is not None]
            row['stream_done']=evidence.done
            if not evidence.done or row['finish']!=('tool_calls' if first else 'stop'):
                raise ValueError('unexpected terminal')
            if first:
                message=assemble_call(events,native=native)
                data=json.dumps(message,sort_keys=True).encode();debug.write_record('fixture-call.json',data);row['call_sha256']=digest(data)
            else:
                row['capture_sha256']=journal.save(row,events,wire)
                row['correct']=score(final_content(events))
        except (ValueError,TypeError,KeyError,OSError,http.client.HTTPException) as exc:
            row['transport_error']=True;row['transport_error_class']=type(exc).__name__
            if isinstance(exc,DeadlineExpired):row['network_timeout_kind']=exc.kind
        finally:
            row['stream_done']=evidence.done;row['outcome']=evidence.outcome();row['seconds']=round(time.monotonic()-start,3);debug.finish(row)
    row['passed']=not row.get('transport_error') and bool(row.get('call_sha256') if first else row.get('capture_sha256'))
    (folder/'result.json').write_text(json.dumps(row,sort_keys=True,indent=2)+'\n')
    return row,message


def run(root):
    root.mkdir(mode=0o700)
    first,message=exchange(root/'first',[{'role':'user','content':TASK}],True)
    rows={'first':first}
    if first['passed']:
        for name,retain in (('retain',True),('omit',False)):
            rows[name],_=exchange(root/name,continuation(message,retain),False)
    result={'rows':rows,'passed':len(rows)==3 and all(r['passed'] for r in rows.values()) and all(rows[n].get('correct') for n in ('retain','omit'))}
    (root/'result.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');return result

if __name__=='__main__':
    os.umask(0o077);result=run(Path(sys.argv[1]));print(json.dumps(result,sort_keys=True),flush=True)
    raise SystemExit(0 if result['passed'] else 1)
