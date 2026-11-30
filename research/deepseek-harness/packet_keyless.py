"""Verify the evidence-only native profile with the real published DSH."""
import json
from pathlib import Path
import sys
import threading

from historical import ROOT, agent
from live import Budget
from packet import packet, source, validate
from smoke import serve


class Scripted:
    def __init__(self, reasoning, output_cap):
        self.budget = Budget(plain=True, allowed_paths={}, reasoning=reasoning, output_cap=output_cap)
        self.errors = []

    def next(self, body):
        self.budget.admit(body)
        prompt = packet(source("a"))
        if not any(m.get("role") == "user" and prompt in str(m.get("content")) for m in body["messages"]):
            raise ValueError("missing exact evidence packet")
        return {"content": json.dumps({"verdict": "CLEAN", "findings": []})}, "stop"


def run(binary, reasoning, output_cap):
    mock = Scripted(reasoning, output_cap)
    server = serve(mock)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    trace = {}
    try:
        raw, reads = agent(binary, server.server_port, "", "", trace, packet=packet(source("a")), reasoning=reasoning, output_cap=output_cap)
        assert validate(raw, source("a"))["verdict"] == "CLEAN"
        assert not reads and not trace["events"]
        assert len(mock.budget.requests) == 1 and not mock.errors
        assert trace["exit"] == 0 and trace["terminal_kind"] == "completed"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)
    (ROOT / ("ci-smoke-receipt/packet-keyless" + ("" if reasoning == "off" else "-low") + ("-8192" if output_cap == 8192 else "") + ".json")).write_text(
        json.dumps({"trace": trace, "requests": mock.budget.requests}, indent=2)+"\n")
    print("PACKET_NATIVE_KEYLESS_PASS")


if __name__ == "__main__":
    for mode, cap in (("off", 2048), ("low", 2048), ("low", 8192)):
        run(str(Path(sys.argv[1]).resolve()), mode, cap)
