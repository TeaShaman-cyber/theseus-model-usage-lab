"""Actual native DSH + MCP + buffered relay, scripted provider, no inference."""
import http.client
import json
import sys
import threading
from roi_tools import Handler, run
from roi_stdio import NAMES
from roi_transfer import evidence
from smoke import serve
from workspace_keyless import result_rows, PREFIX

class Mock:
    def __init__(self):self.count=0;self.errors=[]
    def next(self,body):
        self.count+=1
        if self.count==1:
            assert {t['function']['name'] for t in body['tools']}==NAMES
            assert body['tool_choice']=='auto' and body['max_tokens']==128
            return {'tool_calls':[{'index':0,'id':'impact_test','type':'function','function':{'name':PREFIX+'impact','arguments':'{}'}}]},'tool_calls'
        if self.count!=2:raise ValueError('unexpected turn')
        actual=result_rows(body['messages'],'impact_test')
        if actual!=json.loads(json.dumps([evidence('guard-type')])):raise ValueError('wrong impact packet')
        return {'content':'[["scalar",false,false]]'},'stop'

def check(binary):
    mock=Mock();server=serve(mock);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    class Local(Handler):
        def provider_connection(self):return http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=10)
    try:r=run(binary,'guard-type',handler=Local)
    finally:server.shutdown();server.server_close();thread.join(3)
    if mock.errors or mock.count!=2 or not (r['transport_complete'] and r['score']['detected'] and len(r['verified_results'])==1 and r['db_unchanged']):
        print(json.dumps({k:v for k,v in r.items() if k!='wire'}),file=sys.stderr)
        raise ValueError('actual native tool loop failed')
    return {k:r[k] for k in ('transport_complete','tool_facts','verified_results','provider_to_native_exact','db_unchanged','score','request_count')}

if __name__=='__main__':print(json.dumps(check(sys.argv[1]),sort_keys=True))
