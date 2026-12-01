"""One actual CPU model stream through the native reviewer relay; no quality oracle."""
import hashlib
import http.client
import http.server
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import time

from historical import agent
from live import Budget
from mandatory_context import require_context
from native_comparison import ComparisonHandler
from response_journal import ResponseJournal
from reviewer_telemetry import Recorder
from wire_debug import WireDebug

MODEL = 'phi4-mini-q4'
PROMPT = 'Transport test only. Reply with one short sentence about a cup of tea. Do not use tools.'


def payload(native):
    body = json.loads(native)
    if body.get('tools') or not isinstance(body.get('messages'), list):
        raise ValueError('CPU transport expects no tools')
    return json.dumps({'model': MODEL, 'messages': body['messages'], 'stream': True,
                       'stream_options': {'include_usage': True}, 'max_tokens': 64,
                       'temperature': 0, 'seed': 42}).encode()


def transport_matches(generated, delivered):
    return bool(generated) and generated == delivered


class CPUHandler(ComparisonHandler):
    def provider_connection(self):
        return http.client.HTTPConnection('127.0.0.1', 18080, timeout=45)

    def provider_path(self):
        return "/v1/chat/completions"

    def provider_payload(self, native):
        return payload(native)


class CPUBudget(Budget):
    arm = 'packet'
    failed = False

    def admit(self, body):
        require_context(body['messages'], PROMPT)
        row = super().admit(body)
        row.update(provider='local-cpu', model=MODEL)
        return row


def verify_capture(directory, row, raw):
    wire = (directory/'provider-response.sse').read_bytes()
    terminal = json.loads((directory/'wire-terminal.json').read_text())
    final_bytes = (directory/'provider-final.json').read_bytes()
    final = json.loads(final_bytes)
    digest = lambda b: hashlib.sha256(b).hexdigest()
    events = [json.loads(line[6:]) for line in wire.splitlines()
              if line.startswith(b'data: ') and line != b'data: [DONE]']
    generated = ''.join((c.get('delta') or {}).get('content') or ''
                        for event in events for c in event.get('choices', []))
    return {'wire_sha_matches': digest(wire) == terminal['response_sha256'],
            'journal_sha_matches': digest(final_bytes) == row['capture_sha256'],
            'request_sha_matches': digest((directory/'provider-request.json').read_bytes()) == final['wire_sha256'],
            'final_sha_matches': digest(final['final_content'].encode()) == final['final_sha256'],
            'provider_to_journal_exact': transport_matches(generated, final['final_content']),
            'provider_to_native_exact': transport_matches(generated, raw),
            'wire_bytes': len(wire), 'events': len(events), 'final_chars': len(generated)}


def run(binary, *, handler=CPUHandler, capture=None, network_deadlines=None):
    recorder = Recorder()
    budget = CPUBudget(plain=True, allowed_paths={}, reasoning='off', observer=recorder)
    trace = {}
    with tempfile.TemporaryDirectory(prefix='dsh-cpu-transport-') as d:
        directory = Path(d)
        fd = os.open(d, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        server = http.server.HTTPServer(('127.0.0.1', 0), handler)
        server.budget = budget
        server.network_deadlines = network_deadlines
        server.fixture_repo = None
        server.provider_key = 'loopback-only'
        server.response_journal = ResponseJournal(fd, hashlib.sha256(PROMPT.encode()).hexdigest())
        server.wire_debug = WireDebug(fd)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        error = None
        start = time.monotonic()
        try:
            raw, reads = agent(binary, server.server_port, '', '', trace,
                               packet=PROMPT, observer=recorder)
        except (ValueError, OSError) as exc:
            error = type(exc).__name__
            raw, reads = '', []
        finally:
            server.shutdown()
            server.server_close()
            thread.join(3)
            os.close(fd)
        if capture is not None:
            capture(directory)
        row = budget.requests[0] if len(budget.requests) == 1 else {}
        result = {'model': MODEL, 'transport_only': True, 'native': trace,
                  'request_count': len(budget.requests), 'request': row,
                  'seconds': round(time.monotonic()-start, 3), 'error': error}
        if row.get('capture_status') == 'SAVED':
            result.update(verify_capture(directory, row, raw))
        required = ('wire_sha_matches','journal_sha_matches','request_sha_matches',
                    'final_sha_matches','provider_to_journal_exact','provider_to_native_exact')
        result['passed'] = (not error and not budget.failed and not reads and not trace.get('events')
                            and trace.get('exit') == 0 and trace.get('terminal_kind') == 'completed'
                            and len(budget.requests) == 1 and row.get('http') == 200
                            and row.get('finish') == 'stop' and row.get('stream_done') is True
                            and row.get('wire_capture_status') == 'SAVED'
                            and row.get('downstream_delivery') == 'WRITTEN'
                            and all(result.get(k) is True for k in required))
        return result


if __name__ == '__main__':
    result = run(sys.argv[1])
    print(json.dumps(result, sort_keys=True))
    raise SystemExit(0 if result['passed'] else 1)
