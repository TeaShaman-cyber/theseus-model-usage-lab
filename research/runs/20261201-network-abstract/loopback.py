"""Scaled real HTTP witnesses; original decoder unchanged, local sockets only."""
import http.client
import http.server
import json
from pathlib import Path
import sys
import threading
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'deepseek-harness'))
from stream_evidence import StreamEvidence, read_sse

DATA=b'data: {"choices":[{"index":0,"delta":{"content":"ok"},"finish_reason":"stop"}]}\n\n'
DONE=b'data: [DONE]\n\n'


def run(case, timeout, header, gap, terminal, deadline=6):
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self,*args):
            # Keep local synthetic server logs out of the JSON receipt.
            pass
        def do_GET(self):
            try:
                time.sleep(header)
                self.send_response(200);self.send_header('Content-Type','text/event-stream');self.end_headers()
                time.sleep(gap);self.wfile.write(DATA);self.wfile.flush()
                if terminal=='done':self.wfile.write(DONE);self.wfile.flush()
                elif terminal=='late-eof':time.sleep(.35)
            except OSError:pass
    server=http.server.HTTPServer(('127.0.0.1',0),Handler)
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    conn=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=timeout)
    row={};e=StreamEvidence(row);start=time.monotonic();phase='headers';body_start=None;error=None
    try:
        conn.request('GET','/');r=conn.getresponse();phase='body';body_start=time.monotonic()
        list(read_sse(r,e,deadline=body_start+deadline))
        outcome='COMPLETE' if e.done else 'INCOMPLETE'
    except (OSError,ValueError,http.client.HTTPException) as exc:
        error=type(exc).__name__;outcome='TIMEOUT' if isinstance(exc,TimeoutError) else 'ERROR'
    finally:
        elapsed=time.monotonic()-start
        body_elapsed=None if body_start is None else time.monotonic()-body_start
        conn.close();server.shutdown();server.server_close();thread.join(2)
    return dict(case=case,outcome=outcome,phase=phase,seconds=round(elapsed,4),body_seconds=None if body_elapsed is None else round(body_elapsed,4),deadline=deadline,error=error,done=e.done)


def main():
    rows=[run('short-header-timeout',.12,.35,0,'done'),run('long-header-control',.8,.35,0,'done'),run('short-idle-timeout',.12,0,.35,'done'),run('long-idle-control',.8,0,.35,'done'),run('line-deadline-overshoot',.8,0,.35,'done',.08),run('missing-done',.8,0,0,'eof'),run('late-eof-bypasses-deadline',.8,0,0,'late-eof',.08)]
    expected=['TIMEOUT','COMPLETE','TIMEOUT','COMPLETE','TIMEOUT','INCOMPLETE','INCOMPLETE']
    if [r['outcome'] for r in rows]!=expected or rows[0]['phase']!='headers' or rows[2]['phase']!='body' or rows[4]['body_seconds']<.25 or rows[6]['body_seconds']<.25:
        raise SystemExit(json.dumps(rows))
    print(json.dumps(rows,sort_keys=True,indent=2))

if __name__=='__main__':main()
