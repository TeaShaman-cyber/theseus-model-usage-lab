"""Fixed synthetic arithmetic fixture; no dynamic function dispatch or external tools."""
import json
from live import unique_fields

TASK = 'Call fixture_value once to retrieve the hidden integer. Add five to its returned value. After the tool result, reply with only the resulting integer.'
TOOL = {'type':'function','function':{'name':'fixture_value','description':'Return the integer in a fixed arithmetic fixture. Takes no arguments.','parameters':{'type':'object','properties':{},'additionalProperties':False}}}


def assemble_call(events, *, native=False):
    fields = {'id':'','name':'','arguments':''}
    reasoning = []
    content = []
    for event in events:
        for choice in event.get('choices',[]):
            if choice.get('index',0) != 0:
                raise ValueError('single choice required')
            delta = choice.get('delta') or {}
            reasoning.append(delta.get('reasoning_content') or '')
            content.append(delta.get('content') or '')
            for call in delta.get('tool_calls') or []:
                if call.get('index') != 0 or call.get('type','function') != 'function':
                    raise ValueError('single fixed function required')
                fields['id'] += call.get('id') or ''
                function = call.get('function') or {}
                fields['name'] += function.get('name') or ''
                fields['arguments'] += function.get('arguments') or ''
    message = {'role':'assistant','content':''.join(content) or None,'tool_calls':[{'id':fields['id'],'type':'function','function':{'name':fields['name'],'arguments':fields['arguments']}}]}
    if any(reasoning):
        message['reasoning_content'] = ''.join(reasoning)
    validate_call(message, native=native)
    return message


def validate_call(message, *, native=False):
    calls = message.get('tool_calls') or []
    if len(calls)!=1 or message.get('role')!='assistant':
        raise ValueError('single assistant call required')
    call=calls[0]
    if (not isinstance(call.get('id'),str) or not call['id'] or call.get('type')!='function'
            or call.get('function',{}).get('name')!=('mcp__fixture__fixture_value' if native else 'fixture_value')
            or json.loads(call['function']['arguments'],object_pairs_hook=unique_fields)!={}):
        raise ValueError('unexpected fixed fixture request')
    return call['id']


def continuation(message,retain_reasoning):
    call_id=validate_call(message)
    projected={k:v for k,v in message.items() if k in ('role','content','tool_calls') or (retain_reasoning and k=='reasoning_content')}
    return [{'role':'user','content':TASK},projected,{'role':'tool','tool_call_id':call_id,'content':'17'}]


def score(text):
    return isinstance(text,str) and text.strip()=='22'
