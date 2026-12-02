"""Native DSH ordinary text-history experiment; fixed synthetic inputs, no tools."""
import argparse
import http.server
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading

from cpu_transport import NIM_LIGHTNING_MODEL as MODEL, NIM_CAP as CAP
from history_probe import exchange, payload, digest
from live import unique_fields
from nemotron_history import project_history, FOLLOWUP, score_followup
from synthetic_receipt_review import prompt, score, source
from native_comparison import expected_line

FIRST = prompt('receipt-old')
ROOT = Path(__file__).resolve().parent.parent/'deepseek-harness'
MARKER = 'synthetic reasoning marker'


def native_messages(body):
    if (body.get('model') != MODEL or body.get('stream') is not True
            or type(body.get('max_tokens')) is not int or body['max_tokens'] != CAP
            or body.get('chat_template_kwargs') != {'enable_thinking':True}
            or body.get('tools') or 'thinking' in body or 'reasoning_effort' in body
            or not isinstance(body.get('messages'),list)):
        raise ValueError('unexpected ordinary Nemotron request')
    return project_history(body['messages'])


def scripted(index):
    line = expected_line()
    answer = (json.dumps({'verdict':'BUG','line':line,'quote':source('receipt-old').splitlines()[line-1].strip(),'trigger':True})
              if index == 1 else json.dumps({'true':True,'false':True,'negative':False}))
    common = {'id':f'chatcmpl-fixture-{index}','object':'chat.completion.chunk','created':1,'model':MODEL}
    events = [dict(common,choices=[{'index':0,'delta':{'role':'assistant','reasoning_content':MARKER,'content':answer},'finish_reason':None}]),
              dict(common,choices=[{'index':0,'delta':{},'finish_reason':'stop'}]),
              dict(common,choices=[],usage={'prompt_tokens':10,'completion_tokens':5,'total_tokens':15})]
    return answer,b''.join(('data: '+json.dumps(e)+'\n\n').encode() for e in events)+b'data: [DONE]\n\n'


class Relay(http.server.BaseHTTPRequestHandler):
    def log_message(self,*_):
        pass

    def do_POST(self):
        s = self.server
        try:
            index = len(s.rows)+1
            if self.path != '/v1/chat/completions' or index not in (1,2):
                raise ValueError('outside fixed two-turn experiment')
            size = int(self.headers['Content-Length'])
            if not 0 < size <= 65536:
                raise ValueError('request size')
            raw = self.rfile.read(size)
            if len(raw) != size:
                raise ValueError('partial request')
            body = json.loads(raw,object_pairs_hook=unique_fields)
            messages = native_messages(body)
            users = [m['content'] for m in messages if m['role']=='user']
            assistants = [m['content'] for m in messages if m['role']=='assistant']
            if not any(FIRST in m for m in users):
                raise ValueError('missing original fixture')
            if index == 1 and assistants:
                raise ValueError('unexpected prior answer')
            if index == 2 and (assistants != [s.answers[0]] or not any(FOLLOWUP in m for m in users)):
                raise ValueError('prior answer or follow-up missing')
            raw_path = s.root/f'native-ingress-{index}.json'
            with raw_path.open('xb') as f:
                f.write(raw)
            row = {'turn':index,'ingress_sha256':digest(raw),'projected_sha256':digest(payload(messages)),
                   'native_reasoning_present':any('reasoning_content' in m for m in body['messages']),
                   'projected_reasoning_present':any('reasoning_content' in m for m in messages)}
            s.rows.append(row)
            if s.live:
                folder = s.root/f'turn-{index}'
                result = exchange(folder,messages)
                row['upstream'] = result
                if not result['passed']:
                    raise ValueError('upstream incomplete')
                answer = json.loads((folder/'provider-final.json').read_bytes())['final_content']
                stream = (folder/'provider-response.sse').read_bytes()
            else:
                answer,stream = scripted(index)
            s.answers.append(answer)
            row['final_sha256'] = digest(answer.encode())
            self.send_response(200)
            self.send_header('Content-Type','text/event-stream')
            self.send_header('Content-Length',str(len(stream)))
            self.end_headers()
            self.wfile.write(stream)
        except (ValueError,TypeError,KeyError,OSError) as exc:
            s.errors.append(str(exc))
            self.send_error(502,'experiment incomplete')


def profile(port):
    base = (ROOT/'live.patch.yml').read_text()
    return (base.replace('MOCK_PORT',str(port)).replace('review-mock','nim-history')
            .replace('deepseek-v4.1-flash-1017',MODEL).replace('reasoning: "off"','reasoning: low')
            .replace('maxTokens: 2048',f'maxTokens: {CAP}')
            .replace('thinkingFormat: deepseek','thinkingFormat: chat-template\n          chatTemplateKwargs:\n            enable_thinking: true\n          supportsReasoningEffort: false\n          supportsStore: false\n          supportsDeveloperRole: false\n          requiresReasoningContentOnAssistantMessages: false\n          requiresToolResultName: false')
            .replace('    read: true','    read: false'))


def invoke(args, repo, extra):
    p = subprocess.run([*args,*extra],cwd=repo,capture_output=True,text=True,timeout=190)
    events = [json.loads(line) for line in p.stdout.splitlines()]
    if (p.returncode or not events or events[0].get('type')!='session'
            or events[-1].get('type')!='final' or events[-1].get('reason',{}).get('kind')!='completed'
            or events[0].get('sessionId')!=events[-1].get('sessionId')):
        raise ValueError('native session incomplete')
    return events[0]['sessionId'],events[-1]['text']


def run(root,binary,live=False):
    root.mkdir(mode=0o700)
    server = http.server.HTTPServer(('127.0.0.1',0),Relay)
    server.root,server.live,server.rows,server.answers,server.errors = root,live,[],[],[]
    thread = threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    result = {'live':live,'passed':False}
    try:
        with tempfile.TemporaryDirectory(prefix='nim-native-history-') as tmp:
            d = Path(tmp);d.chmod(0o755)
            repo = d/'repo';repo.mkdir(mode=0o755)
            home = d/'home';home.mkdir(mode=0o700)
            subprocess.run(['sudo','-n','chown','nobody',str(home)],check=True)
            try:
                patch = d/'profile.yml';patch.write_text(profile(server.server_port));patch.chmod(0o644)
                env = {'PATH':str(Path(shutil.which('node')).parent)+':/usr/bin:/bin','HOME':str(home),'DSH_HOME':str(home/'.dsh'),
                       'DSH_MOCK_KEY':'loopback-only','LANG':'C.UTF-8','DSH_PERMISSION_MODE':'read-only','DSH_TELEMETRY_MODE':'DISABLED','CI':'true'}
                args = ['sudo','-n','-u','nobody','--','env','-i',*[f'{k}={v}' for k,v in env.items()],binary,'headless','--patch',str(patch),'--json','--permission-mode','read-only','--approval-policy','never']
                first,answer = invoke(args,repo,[FIRST])
                second,follow = invoke(args,repo,['--session-id',first,FOLLOWUP])
                result.update(same_session=first==second,exact_delivery=server.answers==[answer,follow],
                              first_quality=score('receipt-old',answer),second_quality=score_followup(follow))
                result['passed'] = (len(server.rows)==2 and not server.errors and result['same_session'] and result['exact_delivery']
                                    and result['first_quality']['correct'] and result['second_quality']
                                    and not any(r['projected_reasoning_present'] for r in server.rows))
            finally:
                subprocess.run(['sudo','-n','rm','-rf','--',str(home)],check=True)
    except (ValueError,OSError,subprocess.SubprocessError) as exc:
        result['error']=type(exc).__name__
    finally:
        server.shutdown();server.server_close();thread.join(3)
        result.update(rows=server.rows,errors=server.errors)
        (root/'result.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    return result


if __name__ == '__main__':
    os.umask(0o077)
    parser=argparse.ArgumentParser();parser.add_argument('root',type=Path);parser.add_argument('binary');parser.add_argument('--live',action='store_true');args=parser.parse_args()
    result=run(args.root,args.binary,args.live)
    print(json.dumps(result,sort_keys=True),flush=True)
    raise SystemExit(0 if result['passed'] else 1)
