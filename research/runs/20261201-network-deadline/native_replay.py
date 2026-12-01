"""Paired native DSH relay replay of hard-body cancellation, no inference."""
import hashlib
import http.client
import http.server
import json
from pathlib import Path
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "deepseek-harness"))
from cpu_transport import CPUHandler, run
from stream_evidence import read_sse
from transport_replay import capture
from candidate import cancellation_handle, read_preserving_deadline

BUDGET = .15
DELAY = .65
FIXTURE = ROOT / "runs/20261201-reviewer-cpu-replay/first/fixture.sse"


def replay(binary, raw, case, arm):
    marker = raw.index(b"data: [DONE]")
    prefix = raw[:marker]
    first = raw.splitlines(keepends=True)[0]
    requests = []

    class Upstream(http.server.BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_POST(self):
            self.rfile.read(int(self.headers["Content-Length"]))
            requests.append(1)
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            try:
                if case == "late-eof":
                    self.wfile.write(prefix)
                    self.wfile.flush()
                    time.sleep(DELAY)
                elif case == "late-line":
                    self.wfile.write(first)
                    self.wfile.flush()
                    time.sleep(DELAY)
                    self.wfile.write(raw[len(first):])
                    self.wfile.flush()
                elif case == "early-eof":
                    self.wfile.write(prefix)
                    self.wfile.flush()
                else:
                    self.wfile.write(raw)
                    self.wfile.flush()
            except OSError:
                pass

    upstream = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Upstream)
    thread = threading.Thread(target=upstream.serve_forever, kwargs={"poll_interval": .01})
    thread.start()

    class Connection(http.client.HTTPConnection):
        def getresponse(self):
            # Keep cancellation authority over the same connected socket even
            # when HTTP/1.0 getresponse transfers ownership to HTTPResponse.
            handler.cancel_socket = cancellation_handle(self.sock)
            return super().getresponse()

    class Handler(CPUHandler):
        cancel_socket = None

        def provider_connection(self):
            nonlocal handler
            handler = self
            return Connection("127.0.0.1", upstream.server_port, timeout=2)

        def do_POST(self):
            try:
                super().do_POST()
            finally:
                if self.cancel_socket is not None:
                    self.cancel_socket.close()

        def deliver_stream(self, response, stream):
            start = time.monotonic()
            options = {"forbidden": self.server.provider_key.encode()}
            if arm == "hard":
                reader = read_preserving_deadline(response, stream, self.cancel_socket, start + BUDGET, **options)
            else:
                reader = read_sse(response, stream, deadline=start + BUDGET, **options)
            buffered, events = [], []
            try:
                for line, event in reader:
                    buffered.append(line)
                    if event is not None:
                        events.append(event)
                return buffered, events
            finally:
                stream.row["body_seconds"] = round(time.monotonic() - start, 6)

    handler = None
    records = {}
    try:
        result = run(binary, handler=Handler, capture=lambda d: capture(d, records))
    finally:
        upstream.shutdown()
        upstream.server_close()
        thread.join()

    wire = records["provider-response.sse"]
    terminal = json.loads(records["wire-terminal.json"])
    row = result["request"]
    native = result["native"]
    expected = raw[:marker] + b"data: [DONE]\n" if case == "normal" else prefix
    if case == "late-line":
        expected = first if arm == "hard" else first + raw[len(first):].splitlines(keepends=True)[0]
    exact = wire == expected
    custody = terminal["bytes"] == len(wire) and terminal["response_sha256"] == hashlib.sha256(wire).hexdigest()
    receipt = {"arm": arm, "case": case, "body_seconds": row["body_seconds"],
               "request_count": result["request_count"], "upstream_count": len(requests),
               "outcome": terminal["outcome"], "done": terminal["stream_done"],
               "saved": records["saved"], "delivery": terminal["downstream_delivery"],
               "native_exit": native.get("exit"), "native_terminal": native.get("terminal_kind"),
               "exact_expected_prefix": exact, "custody": custody,
               "bytes": len(wire), "sha256": terminal["response_sha256"]}
    passed = exact and custody and len(requests) == result["request_count"] == 1
    if case == "normal":
        passed = passed and result["passed"] and receipt["saved"]
    else:
        passed = passed and not receipt["saved"] and not receipt["done"] and receipt["native_exit"] != 0
        if case.startswith("late-"):
            if arm == "hard":
                passed = passed and receipt["body_seconds"] < .4 and receipt["outcome"] == "timeout"
            else:
                passed = passed and receipt["body_seconds"] >= .5
        elif case == "early-eof":
            passed = passed and receipt["outcome"] != "timeout"
    receipt["passed"] = bool(passed)
    return receipt


def main():
    raw = FIXTURE.read_bytes()
    rows = [replay(sys.argv[1], raw, case, arm)
            for case in ("normal", "early-eof", "late-eof", "late-line")
            for arm in ("original", "hard")]
    print(json.dumps({"fixture_sha256": hashlib.sha256(raw).hexdigest(),
                      "body_budget_seconds": BUDGET, "delay_seconds": DELAY,
                      "rows": rows}, indent=2, sort_keys=True))
    return all(r["passed"] for r in rows)


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
