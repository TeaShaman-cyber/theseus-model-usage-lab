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
from wire_debug import WireDebug

NATIVE = b'{"messages":[{"content":"native-prompt"}]}'
WIRE = b'{"messages":[{"content":"provider-prompt"}]}'
SSE = b'data: {"choices":[{"index":0,"delta":{"reasoning_content":"reasoning","content":"answer"},"finish_reason":"stop"}]}\n\ndata: [DONE]\n'


class WireDebugTests(unittest.TestCase):
    def run_relay(self, directory, body, status=200, disconnect=False):
        fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        self.addCleanup(os.close, fd)
        debug = WireDebug(fd)
        row = {'tools': [], 'model': 'deepseek-ai/DeepSeek-V4.1-Flash-1017', 'usage': None}
        handler = object.__new__(ComparisonHandler)
        budget = SimpleNamespace(arm='packet', plain=True, allowed_paths={}, observer=SimpleNamespace(calls=[]), failed=False)
        handler.server = SimpleNamespace(budget=budget, fixture_repo=None, provider_key='loopback-only', response_journal=ResponseJournal(fd,'a'*64), wire_debug=debug)
        handler.admitted_payload = Mock(return_value=(NATIVE, row))
        handler.begin_stream = Mock(side_effect=BrokenPipeError() if disconnect else None)
        handler.send_error = Mock()
        handler.wfile = Mock()
        response = Mock(wraps=io.BytesIO(body))
        response.status = status
        response.getheader = Mock(return_value='text/event-stream' if status==200 else 'application/json')
        with patch('native_comparison.http.client.HTTPSConnection') as conn, patch('native_comparison.provider_body', return_value=WIRE):
            conn.return_value.getresponse.return_value = response
            handler.do_POST()
        return row

    def test_exact_wire_and_reasoning_survive_disconnect(self):
        with tempfile.TemporaryDirectory() as d:
            row = self.run_relay(d, SSE, disconnect=True)
            p = Path(d)
            self.assertEqual((p/'native-request.json').read_bytes(), NATIVE)
            self.assertEqual((p/'provider-request.json').read_bytes(), WIRE)
            self.assertEqual((p/'provider-response.sse').read_bytes(), SSE)
            terminal = json.loads((p/'wire-terminal.json').read_text())
            self.assertTrue(terminal['stream_done'])
            self.assertEqual(terminal['downstream_delivery'], 'FAILED')
            self.assertEqual(row['wire_capture_status'], 'SAVED')
            timing = [json.loads(x) for x in (p/'wire-timing.jsonl').read_text().splitlines()]
            self.assertEqual(sum(x['bytes'] for x in timing), len(SSE))
            self.assertTrue(all(x.stat().st_mode & 0o777 == 0o600 for x in p.iterdir()))

    def test_partial_and_error_retained_without_claiming_completion(self):
        for status, body in [(200, SSE.split(b'data: [DONE]')[0]), (502, b'{"error":"fixture"}')]:
            with self.subTest(status=status), tempfile.TemporaryDirectory() as d:
                self.run_relay(d, body, status=status)
                p = Path(d)
                self.assertEqual((p/'provider-response.sse').read_bytes(), body)
                terminal = json.loads((p/'wire-terminal.json').read_text())
                self.assertFalse(terminal['stream_done'])
                self.assertEqual(terminal['http'], status)
                self.assertFalse((p/'provider-final.json').exists())

    def test_private_directory_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            fd=os.open(d,os.O_RDONLY|os.O_DIRECTORY)
            try:
                debug=WireDebug(fd)
                debug.start(NATIVE,WIRE)
                debug.finish({})
                with self.assertRaises(FileExistsError):
                    WireDebug(fd).start(NATIVE,WIRE)
                self.assertEqual((Path(d)/'native-request.json').read_bytes(),NATIVE)
                os.chmod(d,0o755)
                with self.assertRaises(ValueError): WireDebug(fd)
            finally: os.close(fd)

    def test_wire_debug_rejects_path_components_in_artifact_names(self):
        with tempfile.TemporaryDirectory() as d:
            fd = os.open(d, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                debug = WireDebug(fd)
                for name in ("../escape", "nested/file", "/tmp/escape", ".", "..",
                             "nested\\escape", "", "bad\x00name"):
                    with self.subTest(name=repr(name)), self.assertRaises(ValueError):
                        debug.write_record(name, b"not-written")
                self.assertEqual(list(Path(d).iterdir()), [])
                debug.write_record("safe-artifact.json", b"{}")
                self.assertEqual((Path(d) / "safe-artifact.json").read_bytes(), b"{}")
            finally:
                os.close(fd)

    def test_timing_bound_does_not_drop_response_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            fd=os.open(d,os.O_RDONLY|os.O_DIRECTORY)
            try:
                debug=WireDebug(fd)
                debug.start(NATIVE,WIRE)
                with patch('wire_debug.MAX_TIMING',1):
                    debug.append(b'abc')
                    debug.append(b'def')
                debug.finish({})
                p=Path(d)
                self.assertEqual((p/'provider-response.sse').read_bytes(),b'abcdef')
                self.assertTrue(json.loads((p/'wire-terminal.json').read_text())['timing_truncated'])
            finally: os.close(fd)

    def test_native_logs_are_local_and_bounded(self):
        with tempfile.TemporaryDirectory() as d:
            fd=os.open(d,os.O_RDONLY|os.O_DIRECTORY)
            try:
                debug=WireDebug(fd)
                with patch('wire_debug.MAX_NATIVE_LOG',4):
                    debug.native_logs(SimpleNamespace(stdout='abcdef',stderr='oops',returncode=1))
                p=Path(d)
                self.assertEqual((p/'native-stdout.ndjson').read_bytes(),b'abcd')
                self.assertEqual((p/'native-stderr.txt').read_bytes(),b'oops')
                self.assertEqual(json.loads((p/'native-process.json').read_text()),{'exit':1,'truncated':{'native-stdout.ndjson':True,'native-stderr.txt':False}})
            finally: os.close(fd)

    def test_buffered_client_heartbeat_does_not_release_model_content(self):
        from native_comparison import BufferedClient
        handler = Mock()
        row = {}
        client = BufferedClient(handler, row)
        client.start()
        handler.begin_stream.assert_called_once()
        self.assertEqual(handler.wfile.write.call_args.args[0], b': relay buffering\n\n')
        with patch('native_comparison.time.monotonic', return_value=client.next_pulse + 1):
            client.pulse()
        self.assertEqual(handler.wfile.write.call_count, 2)
        client.deliver([b'data: verified\n\n'])
        self.assertEqual(handler.wfile.write.call_args.args[0], b'data: verified\n\n')
        self.assertEqual(row['downstream_delivery'], 'WRITTEN')

    def test_early_disconnect_does_not_interrupt_upstream_collection(self):
        from native_comparison import BufferedClient
        handler = Mock()
        handler.begin_stream.side_effect = BrokenPipeError()
        row = {}
        client = BufferedClient(handler, row)
        client.start()
        client.pulse()
        with self.assertRaises(BrokenPipeError):
            client.deliver([b'data: verified\n\n'])
        self.assertEqual(row['downstream_delivery'], 'FAILED')
