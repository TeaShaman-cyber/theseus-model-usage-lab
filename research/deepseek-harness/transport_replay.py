"""Replay a synthetic CPU SSE fixture over real loopback HTTP, no inference on replay."""
import hashlib
import http.client
import http.server
import json
from pathlib import Path
import socket
import sys
import threading
import time

from cpu_transport import run, transport_profile

RESPONSE_FILE = "provider-response.sse"


def variants(raw):
    marker = b'data: [DONE]'
    end = raw.find(marker)
    first = raw.find(b'data: {')
    if end < 0 or first < 0 or first >= end:
        raise ValueError('not a complete recorded SSE fixture')
    return {'normal': raw, 'delayed': raw, 'disconnect': raw,
            'missing_done': raw[:end], 'partial_json': raw[:first+7]}


def evaluate(case, r):
    if not (r['exact'] and r['request_count']==1 and r['http']==200):
        return False
    if case in ('normal','delayed'):
        return (r['done'] and r['saved'] and r['delivery']=='WRITTEN'
                and r['native_exit']==0 and r['native_terminal']=='completed' and r['native_exact'])
    if case=='disconnect':
        return (r['done'] and r['saved'] and r['delivery']=='FAILED'
                and r['native_exit']!=0 and not r['native_exact'])
    return (not r['done'] and not r['saved'] and r['delivery']=='FAILED'
            and r['native_exit']!=0 and not r['native_exact'])


def upstream(body, delayed):
    class Replay(http.server.BaseHTTPRequestHandler):
        def log_message(self, *_):
            # Suppress local synthetic access logs.
            pass
        def do_POST(self):
            if self.path != '/v1/chat/completions':
                self.send_error(404)
                return
            self.rfile.read(int(self.headers['Content-Length']))
            self.send_response(200)
            self.send_header('Content-Type','text/event-stream')
            self.end_headers()
            for line in body.splitlines(keepends=True):
                if delayed:
                    time.sleep(.06)
                self.wfile.write(line)
                self.wfile.flush()
    return http.server.HTTPServer(('127.0.0.1',0), Replay)


def capture(directory, target):
    for name in (RESPONSE_FILE,'wire-terminal.json','wire-timing.jsonl'):
        p=directory/name
        if p.exists():
            target[name]=p.read_bytes()
    target['saved']=(directory/'provider-final.json').exists()


def replay(binary, case, body, *, provider='local-cpu', network_deadlines=None):
    server=upstream(body,case=='delayed')
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    class Handler(transport_profile(provider).handler):
        def provider_connection(self):
            return http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=10)
        def begin_stream(self):
            if case=='disconnect':
                self.connection.shutdown(socket.SHUT_RDWR)
            super().begin_stream()
    records={}
    try:
        result=run(binary,handler=Handler,capture=lambda d:capture(d,records),
                   provider=provider,network_deadlines=network_deadlines)
    finally:
        server.shutdown();server.server_close();thread.join(3)
    raw=records.get(RESPONSE_FILE,b'')
    terminal=json.loads(records.get('wire-terminal.json',b'{}'))
    timing=[json.loads(line) for line in records.get('wire-timing.jsonl',b'').splitlines()]
    sha=hashlib.sha256(raw).hexdigest()
    exact=raw==body and terminal.get('response_sha256')==sha and terminal.get('bytes')==len(body)
    row=result['request'];native=result['native']
    r={'case':case,'exact':exact,'bytes':len(raw),'sha256':sha,'done':row.get('stream_done'),
       'saved':records.get('saved',False),'delivery':row.get('downstream_delivery'),
       'native_exit':native.get('exit'),'native_terminal':native.get('terminal_kind'),
       'native_exact':result.get('provider_to_native_exact',False),'request_count':result['request_count'],
       'http':row.get('http'),'error':result['error'],'seconds':result['seconds'],
       'timing_span_seconds':(timing[-1]['mono_ns']-timing[0]['mono_ns'])/1e9 if len(timing)>1 else 0}
    r['passed']=evaluate(case,r) and (case!='delayed' or r['timing_span_seconds']>=.3)
    return r


def main(binary):
    directory = Path.cwd()
    # Only the fixed public cup-of-tea fixture is generated; raw private VM traces never enter this route.
    raw={}
    generated=run(binary,capture=lambda d:capture(d,raw))
    if not generated['passed']:
        (directory/'replay.json').write_text(json.dumps({'generation':generated,'passed':False})+'\n')
        return False
    fixture=raw[RESPONSE_FILE]
    (directory/'fixture.sse').write_bytes(fixture)
    rows=[replay(binary,k,v) for k,v in variants(fixture).items()]
    result={'generation':generated,'fixture_sha256':hashlib.sha256(fixture).hexdigest(),
            'generation_calls':1,'replay_calls':len(rows),'rows':rows,'passed':all(r['passed'] for r in rows)}
    (directory/'replay.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    return result['passed']


if __name__=='__main__':
    raise SystemExit(0 if main(sys.argv[1]) else 1)
