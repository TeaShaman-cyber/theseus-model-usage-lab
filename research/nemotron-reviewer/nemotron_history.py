"""Ordinary no-tool history projection for the NVIDIA-specific experiment."""
import json
from live import unique_fields
from synthetic_receipt_review import prompt

FOLLOWUP = ('Recheck the original numbered source, not a hypothetical correction. '
            'For validate_duration(True), validate_duration(False), and validate_duration(-1), '
            'give the actual returned values. Return only a JSON object with Boolean '
            'fields true, false, negative respectively. No tools.')


def project_history(messages):
    projected = []
    for message in messages:
        if (not isinstance(message, dict) or message.get('role') not in ('system','user','assistant')
                or not isinstance(message.get('content'), str) or message.get('tool_calls')
                or message.get('function_call') or message.get('tool_call_id')):
            raise ValueError('ordinary text history required')
        projected.append({'role':message['role'],'content':message['content']})
    return projected


def initial_messages():
    return [{'role':'user','content':prompt('receipt-old')}]


def followup_messages(messages, prior):
    if prior.get('role') != 'assistant':
        raise ValueError('assistant response required')
    return project_history([*messages,prior,{'role':'user','content':FOLLOWUP}])


def score_followup(raw):
    try:
        value = json.loads(raw, object_pairs_hook=unique_fields)
    except (TypeError,ValueError):
        return False
    return (isinstance(value,dict) and set(value)=={'true','false','negative'}
            and value['true'] is True and value['false'] is True and value['negative'] is False)
