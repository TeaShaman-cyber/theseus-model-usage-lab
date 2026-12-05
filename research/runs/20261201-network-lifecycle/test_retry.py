"""Two provider histories, one client observation; no actual retry."""
from contextlib import closing
import http.client
import http.server
import socket
import threading
import unittest


class Provider(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_):
        # Suppress local synthetic access logs only.
        pass

    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        self.server.requests += 1
        self.server.effects += int(self.server.apply)
        self.close_connection = True
        self.connection.shutdown(socket.SHUT_RDWR)


def trial(apply):
    with http.server.HTTPServer(("127.0.0.1", 0), Provider) as server:
        server.apply = apply
        server.requests = server.effects = 0
        worker = threading.Thread(target=server.handle_request)
        worker.start()
        try:
            with closing(http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=1)) as conn:
                conn.request("POST", "/", body=b"synthetic")
                try:
                    conn.getresponse()
                except http.client.RemoteDisconnected as exc:
                    observed = type(exc).__name__
                else:
                    raise RuntimeError("unexpected response")
        finally:
            worker.join(timeout=2)
        if worker.is_alive():
            raise RuntimeError("local provider not retired")
        return {"observation": observed, "requests": server.requests, "effects": server.effects}


class RetryTests(unittest.TestCase):
    def test_disconnect_does_not_prove_not_applied(self):
        a, b = trial(False), trial(True)
        self.assertEqual(a["observation"], b["observation"])
        self.assertEqual((a["requests"], b["requests"]), (1, 1))
        self.assertEqual((a["effects"], b["effects"]), (0, 1))
