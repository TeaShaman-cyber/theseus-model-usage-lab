"""Local process and file-system controls for one-shot dispatch admission."""
import hashlib
import http.server
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

from fence import dispatch_once, AlreadyReserved, marker_name

ID = "a"*64
WIRE = hashlib.sha256(b"synthetic request").hexdigest()
SCRIPT = Path(__file__).with_name("worker.py")


class Provider(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_):
        # Only synthetic loopback traffic.
        pass

    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        self.server.effects += 1
        self.send_response(200)
        self.send_header("Content-Length", "0")
        self.end_headers()


class FenceTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name)
        self.fd = os.open(self.path, os.O_RDONLY | os.O_DIRECTORY)
        self.addCleanup(os.close, self.fd)

    def invoke(self, fn=lambda: "sent", identity=ID, digest=WIRE):
        return dispatch_once(self.fd, identity, digest, fn)

    def test_only_first_call_runs(self):
        self.assertEqual(self.invoke(), "sent")
        with self.assertRaises(AlreadyReserved):
            self.invoke(lambda: self.fail("duplicate dispatch"))

    def test_changed_payload_cannot_rearm_identity(self):
        self.invoke()
        with self.assertRaises(AlreadyReserved):
            self.invoke(digest="b"*64)

    def test_distinct_logical_turns_may_share_payload(self):
        self.assertEqual(self.invoke(), "sent")
        self.assertEqual(self.invoke(identity="c"*64), "sent")

    def test_incomplete_or_corrupt_record_blocks(self):
        for raw in (b"", b"not-json"):
            with self.subTest(raw=raw):
                marker = self.path / marker_name(ID)
                marker.write_bytes(raw)
                with self.assertRaises(AlreadyReserved):
                    self.invoke(lambda: self.fail("corrupt marker rearmed"))
                marker.unlink()

    def test_symlink_blocks_without_following(self):
        (self.path/marker_name(ID)).symlink_to("missing")
        with self.assertRaises(AlreadyReserved):
            self.invoke()
        self.assertFalse((self.path/"missing").exists())

    def test_fsync_failure_prevents_dispatch_and_burns_id(self):
        for failure_call in (1, 2):
            with self.subTest(failure_call=failure_call):
                real = os.fsync
                count = 0
                def fault(fd):
                    nonlocal count
                    count += 1
                    if count == failure_call:
                        raise OSError("injected sync failure")
                    real(fd)
                identity = str(failure_call)*64
                with patch("fence.os.fsync", side_effect=fault), self.assertRaises(OSError):
                    self.invoke(lambda: self.fail("dispatch before durability"), identity=identity)
                with self.assertRaises(AlreadyReserved):
                    self.invoke(identity=identity)

    def test_private_directory_and_identity_required(self):
        for bad in ("../escape", "", "A"*64):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.invoke(identity=bad)
        os.chmod(self.path, 0o755)
        with self.assertRaises(ValueError):
            self.invoke()

    def test_reservation_precedes_effect(self):
        def check():
            row = json.loads((self.path/marker_name(ID)).read_bytes())
            self.assertEqual(row, {"schema":1,"id":ID,"wire_sha256":WIRE,"state":"RESERVED"})
        self.invoke(check)

    def provider(self):
        server = http.server.ThreadingHTTPServer(("127.0.0.1",0), Provider)
        server.effects = 0
        worker = threading.Thread(target=server.serve_forever, kwargs={"poll_interval":.01})
        worker.start()
        self.addCleanup(worker.join)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return server

    def worker(self, server, mode):
        return subprocess.Popen([sys.executable,"-B",str(SCRIPT),str(self.fd),
                                 str(server.server_port),ID,WIRE,mode],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, pass_fds=(self.fd,))

    def finish(self, process):
        out, err = process.communicate(timeout=10)
        self.assertFalse(err, err)
        return process.returncode, out.strip()

    def test_process_crash_before_post_blocks_replay(self):
        server = self.provider()
        self.assertEqual(self.finish(self.worker(server,"before")), (71,b""))
        self.assertEqual(self.finish(self.worker(server,"normal")), (3,b"BLOCKED"))
        self.assertEqual(server.effects,0)

    def test_process_crash_after_post_blocks_replay(self):
        server = self.provider()
        self.assertEqual(self.finish(self.worker(server,"after")), (72,b""))
        self.assertEqual(self.finish(self.worker(server,"normal")), (3,b"BLOCKED"))
        self.assertEqual(server.effects,1)

    def test_eight_processes_one_effect(self):
        server = self.provider()
        workers = [self.worker(server,"normal") for _ in range(8)]
        results = [self.finish(p) for p in workers]
        self.assertEqual(results.count((0,b"SENT")),1)
        self.assertEqual(results.count((3,b"BLOCKED")),7)
        self.assertEqual(server.effects,1)

    def test_callback_failure_cannot_rearm(self):
        def fail():
            raise RuntimeError("unknown dispatch outcome")
        with self.assertRaises(RuntimeError):
            self.invoke(fail)
        with self.assertRaises(AlreadyReserved):
            self.invoke()

    def test_sync_order_precedes_callback(self):
        order = []
        real = os.fsync
        def sync(fd):
            import stat
            order.append("dir" if stat.S_ISDIR(os.fstat(fd).st_mode) else "file")
            real(fd)
        with patch("fence.os.fsync", side_effect=sync):
            self.invoke(lambda: order.append("dispatch"))
        self.assertEqual(order, ["file", "dir", "dispatch"])
