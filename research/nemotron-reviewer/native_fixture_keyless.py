"""Native DSH with a single constant arithmetic MCP fixture and scripted SSE."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading

import smoke
from native_history import profile, invoke, MODEL
from native_fixture import NAME, project
from tool_history import score
from history_probe import digest

TASK='Call the fixture_value function once. Add five to the returned integer and respond with only the resulting integer.'


class Mock:
    def __init__(self):
        self.requests=[]; self.errors=[]; self.projected=None

    def next(self,body):
        if body.get('model')!=MODEL or {t['function']['name'] for t in body.get('tools',[])}!={NAME}:
            raise ValueError('unexpected model or fixture schema')
        self.requests.append(body)
        if len(self.requests)==1:
            return {'reasoning_content':'synthetic fixture marker','tool_calls':[{'index':0,'id':'fixture_1','type':'function','function':{'name':NAME,'arguments':'{}'}}]},'tool_calls'
        if len(self.requests)==2:
            self.projected=project(body['messages'],False)
            if self.projected[-1]!={'role':'tool','tool_call_id':'fixture_1','content':'17'}:
                raise ValueError('wrong fixture result')
            return {'content':'22'},'stop'
        raise ValueError('unexpected extra request')


def run(binary, *, mock=None, server_factory=None):
    smoke.MODEL=MODEL
    scripted = mock is None
    mock=Mock() if scripted else mock
    server=smoke.serve(mock) if server_factory is None else server_factory(mock)
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        with tempfile.TemporaryDirectory(prefix='nim-native-fixture-') as tmp:
            root=Path(tmp);root.chmod(0o755)
            repo=root/'repo';repo.mkdir(mode=0o755);repo.chmod(0o755)  # empty synthetic cwd, independent of private capture umask
            home=root/'home';home.mkdir(mode=0o700)
            subprocess.run(['sudo','-n','chown','nobody',str(home)],check=True)
            try:
                script=root/'fixture.py';shutil.copyfile(Path(__file__).with_name('native_fixture.py'),script);script.chmod(0o444)
                config={'transport':'stdio','serverName':'fixture','command':'/usr/bin/python3','args':['-B',str(script)],'cwd':str(repo),'env':{},'toolCallTimeoutMs':10000,'startupTimeoutMs':10000,'closeTimeoutMs':3000,'expandTemplates':False,'failOnStartupError':True,'reconnect':{'enabled':False}}
                patch=root/'profile.yml';patch.write_text(profile(server.server_port)+'\n- id: mcp-resources\n  disabled: true\n- insert:\n    - id: arithmetic-fixture-mcp\n      name: \'@deepseek-ai/dsh-mcp-client\'\n      config: '+json.dumps(config)+'\n');patch.chmod(0o644)
                env={'PATH':str(Path(shutil.which('node')).parent)+':/usr/bin:/bin','HOME':str(home),'DSH_HOME':str(home/'.dsh'),'DSH_MOCK_KEY':'loopback-only','LANG':'C.UTF-8','DSH_PERMISSION_MODE':'read-only','DSH_TELEMETRY_MODE':'DISABLED','CI':'true'}
                args=['sudo','-n','-u','nobody','--','env','-i',*[f'{k}={v}' for k,v in env.items()],binary,'headless','--patch',str(patch),'--json','--permission-mode','read-only','--approval-policy','never']
                session,answer=invoke(args,repo,[TASK])
                assert session and score(answer) and not mock.errors and len(mock.requests)==2
                raw=mock.requests[1]['messages']; a=project(raw,True);b=mock.projected
                assert a[-2].get('reasoning_content');assert 'reasoning_content' not in b[-2];assert a[-1]==b[-1]
                if scripted: assert a[-2]['reasoning_content']=='synthetic fixture marker'
                return {'passed':True,'live_calls':0 if scripted else len(mock.rows),'requests':2,'native_tool_name':NAME,'result_correlated':True,'native_reasoning_present':True,'projected_reasoning_present':False,'answer':answer,'native_history_sha256':digest(json.dumps(raw,sort_keys=True).encode()),'projected_history_sha256':digest(json.dumps(b,sort_keys=True).encode())}
            finally: subprocess.run(['sudo','-n','rm','-rf','--',str(home)],check=True)
    finally: server.shutdown();server.server_close();thread.join(3)

if __name__=='__main__':
    print(json.dumps(run(sys.argv[1]),sort_keys=True))
