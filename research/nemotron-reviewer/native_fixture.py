"""One constant arithmetic fixture; no model-supplied execution or I/O."""
import json
import sys

NAME='mcp__fixture__fixture_value'
SCHEMA={'type':'object','properties':{},'additionalProperties':False}


def dispatch(method,params):
    if method=='initialize':
        return {'protocolVersion':params.get('protocolVersion','2025-03-26'),'capabilities':{'tools':{}},'serverInfo':{'name':'fixture','version':'1'}}
    if method=='ping': return {}
    if method=='tools/list':
        return {'tools':[{'name':'fixture_value','description':'Return a fixed integer; no arguments.','inputSchema':SCHEMA,'annotations':{'readOnlyHint':True,'openWorldHint':False}}]}
    if method=='tools/call' and params.get('name')=='fixture_value' and params.get('arguments',{})=={}:
        return {'content':[{'type':'text','text':'17'}]}
    raise ValueError('unsupported fixture request')


def project(messages,retain):
    out=[]; pending=None; seen=False
    for m in messages:
        role=m.get('role');content=m.get('content')
        if role in ('system','user') and isinstance(content,str) and pending is None:
            out.append({'role':role,'content':content})
        elif role=='assistant' and not seen and pending is None:
            calls=m.get('tool_calls') or []
            if len(calls)!=1 or calls[0].get('type')!='function' or calls[0].get('function',{}).get('name')!=NAME or json.loads(calls[0]['function']['arguments'])!={}:
                raise ValueError('unexpected fixture call')
            pending=calls[0].get('id')
            if not isinstance(pending,str) or not pending: raise ValueError('missing call ID')
            item={'role':role,'content':content,'tool_calls':calls}
            if retain and isinstance(m.get('reasoning_content'),str): item['reasoning_content']=m['reasoning_content']
            out.append(item);seen=True
        elif role=='tool' and pending is not None and m.get('tool_call_id')==pending:
            if isinstance(content,list) and len(content)==1 and content[0].get('type')=='text': content=content[0].get('text')
            if content!='17': raise ValueError('unexpected fixture output')
            out.append({'role':role,'tool_call_id':pending,'content':content});pending=None
        else: raise ValueError('unexpected message')
    if pending is not None: raise ValueError('missing fixture result')
    return out


def main():
    for line in sys.stdin:
        request=json.loads(line)
        if 'id' not in request: continue
        response={'jsonrpc':'2.0','id':request['id']}
        try: response['result']=dispatch(request.get('method'),request.get('params',{}))
        except (ValueError,TypeError): response['error']={'code':-32602,'message':'Unsupported fixture request'}
        print(json.dumps(response),flush=True)

if __name__=='__main__': main()
