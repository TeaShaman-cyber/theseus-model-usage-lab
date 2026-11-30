"""Use the actual native read-only agent on the historical fixture, no real provider."""
import json
from pathlib import Path
import sys
import threading

from historical import ROOT, agent, parse_review, source_case
from smoke import MODEL, check_result, serve


class Scripted:
    def __init__(self):
        self.count = 0
        self.errors = []

    def next(self, body):
        if (body.get("model") != MODEL or self.count > 2
                or {t["function"]["name"] for t in body.get("tools", [])} != {"read"}):
            raise ValueError("unexpected historical mock call")
        i = self.count
        self.count += 1
        if i:
            check_result(body["messages"], f"fixture_{i}",
                         ("workflow_dispatch", "check-diff.py")[i-1])
        if i == 2:
            return {"content": json.dumps({"verdict": "BUG", "findings": [
                {"line": 28, "trigger": "workflow_dispatch", "expected": "diff check",
                 "observed": "skipped"}]})}, "stop"
        return {"tool_calls": [{"index": 0, "id": f"fixture_{i+1}", "type": "function",
                                "function": {"name": "read", "arguments": json.dumps(
                                    {"file_path": ("reviewer-qa.yml", "tools/dev/specd-check")[i], "offset": 1, "limit": 100})}}]}, "tool_calls"


def run(binary):
    mock = Scripted()
    server = serve(mock)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    trace = {}
    try:
        raw, reads = agent(binary, server.server_port, source_case("a"),
                           (ROOT / "fixtures/specd-check").read_text(), trace)
        assert parse_review(raw)["verdict"] == "BUG"
        assert reads == ["reviewer-qa.yml", "specd-check"]
        assert mock.count == 3 and not mock.errors
        assert trace["exit"] == 0 and trace["terminal_kind"] == "completed"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)
        (ROOT / "ci-smoke-receipt/historical-keyless.json").write_text(json.dumps(trace, indent=2)+"\n")
    print("HISTORICAL_NATIVE_KEYLESS_PASS")


if __name__ == "__main__":
    run(str(Path(sys.argv[1]).resolve()))
