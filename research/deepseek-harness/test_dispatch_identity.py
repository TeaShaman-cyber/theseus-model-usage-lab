"""Actual native relay with opt-in durable single-packet identity."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest

from test_network_deadline import local_provider
from test_connection_ownership import make_handler, DATA
from response_journal import ResponseJournal
from dispatch_identity import PacketDispatch

IDENTITY = "a"*64
WIRE = b'{"model":"synthetic-model","messages":[]}'


def run_packet(directory, server, *, identity=IDENTITY, wire=WIRE, packet=True):
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        relay = make_handler(server, False)
        relay.send_error = lambda *_: None
        relay.provider_payload = lambda _: wire
        relay.server.budget.arm = "packet" if packet else "file"
        relay.server.budget.plain = True
        relay.server.response_journal = ResponseJournal(fd, "b"*64)
        relay.server.packet_dispatch = PacketDispatch(fd, identity)
        relay.do_POST()
        return relay.row, relay.wfile.getvalue()
    finally:
        os.close(fd)


class IdentityTests(unittest.TestCase):
    def test_completed_packet_reopened_directory_blocks_duplicate(self):
        with tempfile.TemporaryDirectory() as d, local_provider("normal") as server:
            row, output = run_packet(d, server)
            self.assertEqual((row["outcome"], output, server.requests), ("stop", DATA, 1))
            marker = json.loads((Path(d)/"dispatch-reservation.json").read_bytes())
            final = json.loads((Path(d)/"provider-final.json").read_bytes())
            self.assertEqual(marker["logical_id"], IDENTITY)
            self.assertEqual(marker["model"], "synthetic-model")
            self.assertEqual(marker["endpoint"], ["http", "127.0.0.1", server.server_port, "/"])
            self.assertEqual(marker["wire_sha256"], hashlib.sha256(WIRE).hexdigest())
            self.assertEqual(final["wire_sha256"], marker["wire_sha256"])
            self.assertEqual(final["logical_id"], IDENTITY)
            self.assertEqual(final["dispatch_sha256"], hashlib.sha256((Path(d)/"dispatch-reservation.json").read_bytes()).hexdigest())
            row, output = run_packet(d, server)
            self.assertEqual((row["outcome"], output, server.requests), ("transport_error", b"", 1))
            self.assertEqual(row["dispatch_status"], "BLOCKED")

    def test_incomplete_packet_cannot_be_retried_or_reidentified(self):
        with tempfile.TemporaryDirectory() as d, local_provider("partial-done") as server:
            run_packet(d, server)
            self.assertFalse((Path(d)/"provider-final.json").exists())
            for identity, wire in ((IDENTITY,WIRE), ("c"*64,WIRE), (IDENTITY,WIRE+b" ")):
                row, output = run_packet(d, server, identity=identity, wire=wire)
                self.assertEqual((row["dispatch_status"], output, server.requests), ("BLOCKED", b"", 1))

    def test_nonpacket_never_dispatches(self):
        with tempfile.TemporaryDirectory() as d, local_provider("normal") as server:
            row, output = run_packet(d, server, packet=False)
            self.assertEqual((row["outcome"], output, server.requests), ("transport_error", b"", 0))

    def test_invalid_envelope_never_dispatches(self):
        for wire in (b"{}", b'{"model":"a","model":"b"}', b'{"model":1}', b'{"model":"x","tools":[{}]}'):
            with self.subTest(wire=wire), tempfile.TemporaryDirectory() as d, local_provider("normal") as server:
                row, output = run_packet(d, server, wire=wire)
                self.assertEqual((row["outcome"], output, server.requests), ("transport_error", b"", 0))
                self.assertFalse((Path(d)/"dispatch-reservation.json").exists())

    def test_existing_empty_marker_blocks(self):
        with tempfile.TemporaryDirectory() as d, local_provider("normal") as server:
            (Path(d)/"dispatch-reservation.json").touch()
            row, output = run_packet(d, server)
            self.assertEqual((row["dispatch_status"], output, server.requests), ("BLOCKED", b"", 0))

    def test_existing_legacy_final_blocks_without_reservation(self):
        with tempfile.TemporaryDirectory() as d, local_provider("normal") as server:
            final = Path(d)/"provider-final.json"
            final.write_bytes(b"prior result")
            row, output = run_packet(d, server)
            self.assertEqual((row["dispatch_status"], output, server.requests), ("BLOCKED", b"", 0))
            self.assertEqual(final.read_bytes(), b"prior result")

    def test_fsync_failure_blocks_send_and_later_reopen(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d, local_provider("normal") as server:
            with patch("dispatch_identity.os.fsync", side_effect=OSError("injected")):
                row, output = run_packet(d, server)
            self.assertEqual((row["dispatch_status"], output, server.requests), ("BLOCKED", b"", 0))
            self.assertTrue((Path(d)/"dispatch-reservation.json").exists())
            row, output = run_packet(d, server)
            self.assertEqual((row["dispatch_status"], output, server.requests), ("BLOCKED", b"", 0))
