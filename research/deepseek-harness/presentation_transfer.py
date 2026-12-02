"""Fixed, no-tool DeepSeek presentation calibration; explicit invocation only."""
from contextlib import ExitStack
import hashlib
import http.client
import json
import os
import time

from cpu_quality import prompt_for, assess
from packet import source
from provider_experiment import HOST, PATH, MODEL
from dispatch_identity import PacketDispatch
from network_deadline import NetworkDeadlines, ResponseWindow, DeadlineReader, DeadlineExpired
from response_journal import ResponseJournal, final_content
from stream_evidence import StreamEvidence, read_sse
from wire_debug import WireDebug, MAX_RESPONSE

ARMS=('json','text','producer')
PRODUCER="""
Related producer source (evidence only; findings remain restricted to target).
TeaShaman-cyber/theseus-dreaming-worker @ 0958a0429c54415173c59344ba7c8eb26d0eff52
research/openrca/trace_batch.py
source_sha256: 5eae38e079b2c0bca5b036e27ee9a74096bda003991eb083e8516ec533e24291
0084 |             source,target,stats=aggregate_spans(reader)
0085 |         if not stats['valid']:raise ValueError('no valid spans')
0086 |         series={'M':metrics,'T':trace_series(source,'trace_source'),'D':trace_series(target,'jdbc_target')}
0122 |         output={'day':day,'revision':REV,'files':files,'span_counts':stats,'bucket_counts':{'source':len(source),'target':len(target)},'series_counts':{k:len(v) for k,v in series.items()},'rows':rows,'seconds':time.monotonic()-begin}
0123 |     if tokenizer_info is not None:output['tokenizer']=tokenizer_info
0124 |     write_new(out,(json.dumps(output,indent=2,allow_nan=False)+'\\n').encode())
"""


def digest(data):
    return hashlib.sha256(data).hexdigest()


def prompt(arm):
    if arm not in ARMS:
        raise ValueError('unknown calibration arm')
    task=prompt_for('a','numbered')
    if arm=='json':
        return task
    prefix,encoded=task.rstrip('\n').rsplit('\n',1)
    view=json.loads(encoded);segment=view['segments'][0]
    metadata=''.join(f'{key}: {view[key]}\n' for key in ('target','completeness','qa_coverage'))
    metadata+='segments:\n'+''.join(f'{key}: {segment[key]}\n' for key in ('path','source_sha256','start','end'))
    literal=prefix+'\n'+metadata+'numbered_text:\n'+segment['numbered_text']
    return literal+PRODUCER if arm=='producer' else literal


def wire(arm):
    return json.dumps({'model':MODEL,'messages':[{'role':'user','content':prompt(arm)}],
                       'stream':True,'stream_options':{'include_usage':True},
                       'temperature':1,'top_p':1,'reasoning_effort':'low',
                       'response_format':{'type':'json_object'}}).encode()


def exchange(folder,arm):
    payload=wire(arm)
    row={'arm':arm,'model':MODEL,'tools':[],'http':None,'finish':None,
         'source_sha256':digest(source('a').encode()),'prompt_sha256':digest(prompt(arm).encode())}
    evidence=StreamEvidence(row);start=time.monotonic()
    folder.mkdir(mode=0o700)
    with ExitStack() as stack:
        fd=os.open(folder,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW);stack.callback(os.close,fd)
        debug=WireDebug(fd);journal=ResponseJournal(fd,row['prompt_sha256'])
        conn=http.client.HTTPSConnection(HOST,timeout=120);stack.callback(conn.close)
        debug.start(payload,payload)
        try:
            PacketDispatch(fd,digest(payload)).reserve(journal,conn,PATH,payload,row)
            window=ResponseWindow(NetworkDeadlines(120,1800,1920))
            conn.request('POST',PATH,body=payload,headers={'Content-Type':'application/json','Accept':'text/event-stream'})
            response=window.headers(conn,stack);row['http']=response.status;debug.response_headers(response)
            with window.body() as check:
                if response.status!=200 or 'text/event-stream' not in response.getheader('Content-Type',''):
                    debug.error_body(response);raise ValueError('provider response rejected')
                events=[event for _,event in read_sse(DeadlineReader(debug.wrap(response),check),evidence,max_stream=MAX_RESPONSE) if event is not None]
            row['stream_done']=evidence.done
            if evidence.done and row['finish']=='stop':
                row['capture_sha256']=journal.save(row,events,payload)
        except (ValueError,TypeError,KeyError,OSError,http.client.HTTPException) as exc:
            row.update(transport_error=True,transport_error_class=type(exc).__name__)
            if isinstance(exc,DeadlineExpired):row['network_timeout_kind']=exc.kind
        finally:
            row.update(stream_done=evidence.done,outcome=evidence.outcome(),seconds=round(time.monotonic()-start,3));debug.finish(row)
    row['completed']=bool(row.get('capture_sha256') and row['outcome']=='stop' and not row.get('transport_error'))
    if row['completed']:
        raw=json.loads((folder/'provider-final.json').read_bytes())['final_content']
        row['quality']=assess(raw,source('a'),True)
    else:
        row['quality']=None
    (folder/'result.json').write_text(json.dumps(row,sort_keys=True,indent=2)+'\n')
    return row


def run(root,*,authorized=False):
    if authorized is not True:
        raise PermissionError('explicit paid calibration authorization required')
    root.mkdir(mode=0o700);rows=[]
    for arm in ARMS:
        row=exchange(root/arm,arm);rows.append(row)
        (root/'result.json').write_text(json.dumps({'rows':rows},sort_keys=True,indent=2)+'\n')
        print(json.dumps({k:row.get(k) for k in ('arm','http','finish','completed','quality','usage','estimated_cost')},sort_keys=True),flush=True)
        if row['http']!=200:break
    return rows
