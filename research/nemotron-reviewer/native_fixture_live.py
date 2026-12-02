"""Live NIM interoperability experiment for the single constant arithmetic fixture."""
import http.server
import json
import os
from pathlib import Path
import sys

from live import unique_fields
from history_probe import digest
from native_fixture import NAME, project
from native_fixture_keyless import TASK, run as native_run
from native_history import MODEL, CAP
from tool_history_probe import exchange, fixture_wire


def admit(body,prior):
    tools=body.get('tools',[])
    if (body.get('model')!=MODEL or body.get('stream') is not True or body.get('max_tokens')!=CAP
            or body.get('chat_template_kwargs')!={'enable_thinking':True}
            or len(tools)!=1 or tools[0].get('function',{}).get('name')!=NAME):
        raise ValueError('unexpected native fixture envelope')
    messages=project(body['messages'],False)
    if not any(m['role']=='user' and TASK in m['content'] for m in messages):
        raise ValueError('fixed arithmetic task missing')
    tail=[m for m in messages if m['role'] in ('assistant','tool')]
    if prior is None:
        if tail: raise ValueError('unexpected prior tool call')
    elif len(tail)!=2 or tail[0]['tool_calls']!=prior['tool_calls']:
        raise ValueError('previous fixture call or result missing')
    return [{'role':'user','content':TASK},*tail]


class State:
    def __init__(self,root):
        self.root=root;self.requests=[];self.errors=[];self.rows=[];self.prior=None;self.projected=None;self.attempts=0


class Relay(http.server.BaseHTTPRequestHandler):
    def log_message(self,*_): pass

    def do_POST(self):
        s=self.server.state
        try:
            s.attempts+=1
            index=s.attempts
            if self.path!='/v1/chat/completions' or index not in (1,2):
                raise ValueError('outside two-turn arithmetic experiment')
            size=int(self.headers['Content-Length'])
            if not 0<size<=65536: raise ValueError('request size')
            raw=self.rfile.read(size)
            if len(raw)!=size: raise ValueError('partial request')
            with (s.root/f'native-ingress-{index}.json').open('xb') as f: f.write(raw)
            body=json.loads(raw,object_pairs_hook=unique_fields)
            messages=admit(body,s.prior)
            s.requests.append(body)
            if index==2: s.projected=messages
            folder=s.root/f'turn-{index}'
            row,call=exchange(folder,messages,index==1,native=True)
            s.rows.append({'turn':index,'ingress_sha256':digest(raw),'projected_sha256':digest(fixture_wire(messages,index==1,native=True)),'upstream':row})
            if not row['passed']: raise ValueError('incomplete upstream response')
            if index==1: s.prior=call
            stream=(folder/'provider-response.sse').read_bytes()
            self.send_response(200);self.send_header('Content-Type','text/event-stream');self.send_header('Content-Length',str(len(stream)));self.end_headers();self.wfile.write(stream)
        except (ValueError,TypeError,KeyError,OSError) as exc:
            s.errors.append(str(exc));self.send_error(502,'arithmetic fixture incomplete')


def server_factory(state):
    server=http.server.HTTPServer(('127.0.0.1',0),Relay);server.state=state;return server


def run(root,binary):
    root.mkdir(mode=0o700);state=State(root);result={'passed':False}
    try:
        result.update(native_run(binary,mock=state,server_factory=server_factory))
        result['passed']=bool(result['passed'] and len(state.rows)==2 and state.rows[1]['upstream'].get('correct'))
    except (ValueError,AssertionError,OSError) as exc:
        result['error']=type(exc).__name__
    finally:
        result.update(rows=state.rows,errors=state.errors)
        (root/'result.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    return result

if __name__=='__main__':
    os.umask(0o077);result=run(Path(sys.argv[1]),sys.argv[2]);print(json.dumps(result,sort_keys=True),flush=True);raise SystemExit(0 if result['passed'] else 1)
