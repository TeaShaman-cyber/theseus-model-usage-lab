import hashlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from native_comparison import ComparisonHandler
from response_journal import ResponseJournal


ANSWER = '{"verdict":"UNKNOWN","findings":[]}'
WIRE = b'{"messages":[{"content":"REQUEST_NOT_PERSISTED"}]}'


def sse(*, done=True, tool=False, finish='stop'):
    delta = {'content': ANSWER, 'reasoning_content': 'REASONING_NOT_PERSISTED'}
    if tool:
        delta['tool_calls'] = [{'index': 0, 'id': 'c', 'function': {'name': 'read', 'arguments': '{}'}}]
    events = [{'choices': [{'index': 0, 'delta': delta, 'finish_reason': finish}]},
              {'choices': [], 'usage': {'prompt_tokens': 10, 'completion_tokens': 20, 'total_tokens': 30}}]
    response = Mock(wraps=io.BytesIO(b''.join(b'data: '+json.dumps(x).encode()+b'\n\n' for x in events)+(b'data: [DONE]\n\n' if done else b'')))
    response.status = 200
    response.getheader = Mock(return_value='text/event-stream')
    return response


class ResponseJournalTests(unittest.TestCase):
    def run_relay(self, directory, response, disconnect=False, capture=True, arm='packet'):
        fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        self.addCleanup(os.close, fd)
        journal = ResponseJournal(fd, 'a'*64) if capture else None
        row = {'tools': [], 'model': 'deepseek-ai/DeepSeek-V4.1-Flash-1017', 'usage': None}
        handler = object.__new__(ComparisonHandler)
        budget = SimpleNamespace(arm=arm, plain=True, allowed_paths={}, observer=SimpleNamespace(calls=[]), failed=False)
        handler.server = SimpleNamespace(budget=budget, fixture_repo=None, provider_key='loopback-only', response_journal=journal)
        handler.admitted_payload = Mock(return_value=(b'{}', row))
        handler.begin_stream = Mock()
        handler.send_error = Mock()
        handler.wfile = Mock()
        if disconnect:
            def failed_write(_):
                self.assertTrue((Path(directory)/'provider-final.json').exists())
                raise BrokenPipeError()
            handler.wfile.write.side_effect = failed_write
        with patch('native_comparison.http.client.HTTPSConnection') as conn, patch('native_comparison.provider_body', return_value=WIRE):
            conn.return_value.getresponse.return_value = response
            handler.do_POST()
        return row, budget, handler

    def test_receipt_survives_downstream_disconnect(self):
        with tempfile.TemporaryDirectory() as d:
            row, budget, handler = self.run_relay(d, sse(), disconnect=True)
            path = Path(d)/'provider-final.json'
            raw = path.read_text()
            r = json.loads(raw)
            self.assertEqual(r['final_content'], ANSWER)
            self.assertEqual(r['wire_sha256'], hashlib.sha256(WIRE).hexdigest())
            self.assertEqual(r['prompt_sha256'], 'a'*64)
            self.assertEqual(r['usage']['total_tokens'], 30)
            self.assertEqual(r['finish'], 'stop')
            self.assertNotIn('REASONING_NOT_PERSISTED', raw)
            self.assertNotIn('REQUEST_NOT_PERSISTED', raw)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(row['capture_status'], 'SAVED')
            self.assertEqual(row['downstream_delivery'], 'FAILED')
            self.assertTrue(budget.failed)
            self.assertEqual(budget.observer.calls[0]['outcome'], 'transport_error')
            handler.send_error.assert_not_called()

    def test_success_and_opt_out(self):
        for capture in (True, False):
            with self.subTest(capture=capture), tempfile.TemporaryDirectory() as d:
                row, budget, _ = self.run_relay(d, sse(), capture=capture)
                self.assertFalse(budget.failed)
                self.assertEqual((Path(d)/'provider-final.json').exists(), capture)
                if capture:
                    self.assertEqual(row['downstream_delivery'], 'WRITTEN')
                    self.assertEqual(row['capture_status'], 'SAVED')

    def test_incomplete_or_tools_never_saved_as_final(self):
        for response in (sse(done=False), sse(tool=True), sse(finish='length')):
            with tempfile.TemporaryDirectory() as d:
                self.run_relay(d, response)
                self.assertFalse((Path(d)/'provider-final.json').exists())

    def test_existing_receipt_never_overwritten(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'provider-final.json'
            path.write_text('prior')
            row, budget, _ = self.run_relay(d, sse())
            self.assertEqual(path.read_text(), 'prior')
            self.assertEqual(row['capture_status'], 'ERROR')
            self.assertEqual(row['downstream_delivery'], 'WRITTEN')
            self.assertFalse(budget.failed)

    def test_nonprivate_directory_refused(self):
        with tempfile.TemporaryDirectory() as d:
            os.chmod(d, 0o755)
            fd = os.open(d, os.O_RDONLY | os.O_DIRECTORY)
            try:
                with self.assertRaises(ValueError):
                    ResponseJournal(fd, 'a'*64)
            finally:
                os.close(fd)

    def test_journal_rejects_non_packet_scope(self):
        with tempfile.TemporaryDirectory() as d:
            row, budget, handler = self.run_relay(d, sse(), arm='file')
            self.assertTrue(budget.failed)
            self.assertFalse((Path(d)/'provider-final.json').exists())
            handler.begin_stream.assert_not_called()
