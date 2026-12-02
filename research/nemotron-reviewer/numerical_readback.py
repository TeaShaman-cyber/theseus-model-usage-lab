"""Offline readback of synthetic numerical calibration; never calls a model."""
import json
from pathlib import Path
import sys

from cpu_quality import assess
from cpu_transport import verify_capture
from numerical_pairs import packet
from numerical_run import MANIFEST_SHA, digest, plan, verify_plan


def require(condition, label):
    if not condition:
        raise ValueError(label)


def verify_row(root, item, *, evaluate=None):
    pin, row = item['plan'], item['result']
    directory = root / pin['id']
    result = {'plan': pin, 'completed': bool(row.get('completed')), 'custody_verified': False,
              'http': row.get('http'), 'outcome': row.get('outcome')}
    if not (directory / 'result.json').is_file():
        require(not result['completed'], 'completed attempt lacks result')
        return result
    require(json.loads((directory / 'result.json').read_text()) == row, 'row mismatch')
    request = (directory / 'provider-request.json').read_bytes()
    require(digest(request) == pin['wire_sha256'], 'request mismatch')
    marker = (directory / 'dispatch-reservation.json').read_bytes()
    require(digest(marker) == row['dispatch_sha256'], 'dispatch mismatch')
    require(json.loads(marker)['wire_sha256'] == pin['wire_sha256'], 'dispatch request mismatch')
    stream = (directory / 'provider-response.sse').read_bytes()
    terminal = json.loads((directory / 'wire-terminal.json').read_text())
    require(digest(stream) == terminal['response_sha256'] and len(stream) == terminal['bytes'],
            'stream mismatch')
    result.update(custody_verified=True, wire_bytes=len(stream), wire_sha256=digest(stream),
                  dispatch_sha256=digest(marker))
    if not result['completed']:
        return result
    final = json.loads((directory / 'provider-final.json').read_text())
    checks = verify_capture(directory, row, final['final_content'])
    require(all(checks[k] for k in ('wire_sha_matches', 'journal_sha_matches', 'request_sha_matches',
                                   'final_sha_matches', 'provider_to_journal_exact')), 'journal mismatch')
    lines = stream.splitlines()
    require(lines.count(b'data: [DONE]') == 1, 'terminal mismatch')
    events = [json.loads(line[6:]) for line in lines if line.startswith(b'data: ') and line != b'data: [DONE]']
    finishes = [c['finish_reason'] for event in events for c in event.get('choices', []) if c.get('finish_reason')]
    require(finishes == ['stop'], 'finish mismatch')
    usage = [e['usage'] for e in events if isinstance(e.get('usage'), dict)]
    if row.get('usage'):
        require(bool(usage) and all(usage[-1][k] == v for k, v in row['usage'].items()), 'usage mismatch')
        require(usage[-1].get('completion_tokens_details', {}).get('reasoning_tokens') ==
                row.get('reasoning_tokens'), 'reasoning usage mismatch')
    quality = (evaluate(pin, final['final_content']) if evaluate is not None
               else assess(final['final_content'], packet(pin['case'])['segments'][0]['text'], True))
    require(quality == row['quality'], 'quality mismatch')
    result.update(quality=quality, usage=row.get('usage'), reasoning_tokens=row.get('reasoning_tokens'),
                  seconds=row.get('seconds'), cached_tokens=row.get('cached_tokens'),
                  aliases=sorted({e['model'] for e in events if e.get('model')}),
                  final_sha256=final['final_sha256'], capture_sha256=row['capture_sha256'])
    # Diagnostic only, including invalid findings; never changes the acceptance gate.
    try:
        diagnostic = json.loads(final['final_content'])
    except ValueError:
        diagnostic = None
    if isinstance(diagnostic, dict):
        result['diagnostic'] = diagnostic
    return result


def readback(root):
    snapshot = json.loads((root / 'result.json').read_text())
    schedule = plan()
    verify_plan(schedule)
    require(snapshot['manifest_sha256'] == MANIFEST_SHA and snapshot['planned'] == len(schedule),
            'manifest mismatch')
    require([x['plan'] for x in snapshot['rows']] == schedule[:len(snapshot['rows'])], 'schedule mismatch')
    require(snapshot['status'] != 'COMPLETE' or len(snapshot['rows']) == len(schedule), 'incomplete schedule')
    rows = [verify_row(root, item) for item in snapshot['rows']]
    return {'status': snapshot['status'], 'planned': len(schedule), 'rows': rows,
            'stop_reason': snapshot.get('stop_reason'), 'manifest_sha256': MANIFEST_SHA}


if __name__ == '__main__':
    print(json.dumps(readback(Path(sys.argv[1])), sort_keys=True, indent=2))
