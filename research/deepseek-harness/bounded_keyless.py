"""Exercise the actual bounded relay and native DSH against a local scripted upstream."""
import io
import json
import os
from pathlib import Path
import sys
import time
from unittest.mock import patch

from historical import ROOT, HASHES, agent, parse_review, source_case, relay, plain
from historical_keyless import Scripted
from live import Budget
from packet import PINS, packet, source
from reviewer_telemetry import Recorder, finish_attempt, project


class Reply(io.BytesIO):
    status = 200

    def getheader(self, *_):
        return "text/event-stream"


def upstream(script):
    class Connection:
        def __init__(self, *_args, **_kwargs):
            self.body = None

        def request(self, _method, _path, body, **_kwargs):
            self.body = json.loads(body)

        def getresponse(self):
            delta, finish = script(self.body)
            chunks = [
                {"choices": [{"index": 0, "delta": delta, "finish_reason": None}]},
                {"choices": [{"index": 0, "delta": {}, "finish_reason": finish}]},
                {"choices": [], "usage": {"prompt_tokens": 10,
                    "completion_tokens": 2048 if finish == "length" else 5,
                    "completion_tokens_details": {"reasoning_tokens": 2048 if finish == "length" else 0}}}
            ]
            return Reply(b"".join(("data: " + json.dumps(c) + "\n\n").encode() for c in chunks)
                         + b"data: [DONE]\n\n")

        def close(self):
            pass
    return Connection


def accept_native(binary):
    recorder = Recorder()
    checker = (ROOT / "fixtures/specd-check").read_text()
    fixture = source_case("a")
    budget = Budget(allowed_paths={"reviewer-qa.yml": len(fixture.splitlines()),
                                  "tools/dev/specd-check": len(checker.splitlines())},
                    observer=recorder)
    scripted = Scripted()
    row = {"status": "INCOMPLETE", "source_sha256": HASHES["a"], "trace": {}}
    with patch("live.http.client.HTTPSConnection", upstream(scripted.next)):
        with relay("fixture-key", budget) as port:
            raw, reads = agent(binary, port, fixture, checker, row["trace"], observer=recorder)
    if (parse_review(raw)["verdict"] != "BUG" or reads != ["reviewer-qa.yml", "specd-check"]
            or scripted.count != 3 or scripted.errors
            or budget.requests[-1]["outcome"] != "stop"):
        raise ValueError("native bounded fixture failed")
    row["status"] = "COMPLETED"
    return recorder, row, "bounded"


def exhaust_direct():
    recorder = Recorder()
    budget = Budget(plain=True, allowed_paths={}, reasoning="low", observer=recorder)
    with patch("live.http.client.HTTPSConnection",
               upstream(lambda _: ({"reasoning_content": "synthetic reasoning"}, "length"))):
        with relay("fixture-key", budget) as port:
            raw, _ = plain(port, "", "", prompt=packet(source("a")), reasoning="low")
    if raw or len(budget.requests) != 1 or budget.requests[0]["outcome"] != "budget_exhausted":
        raise ValueError("length fixture failed")
    return recorder, {"status": "INCOMPLETE", "source_sha256": PINS["a"]}, "direct"


def main(binary):
    receipts = []
    for run in (lambda: accept_native(binary), exhaust_direct):
        recorder, row, mode = run()
        _, facts = project(recorder.events, recorder.calls, recorder.start, time.time_ns(),
                           recorder.exit_code, row["status"] == "COMPLETED", "a" * 40,
                           mode=mode, mock=True)
        if mode == "bounded" and not (facts["completed"] and facts["correlated"] and facts["tool_results"] == 2):
            raise ValueError("native trace evidence mismatch")
        if mode == "direct" and (facts["completed"] or facts["budget_exhausted"] != 1):
            raise ValueError("incomplete trace mislabeled")
        print(mode, json.dumps(facts, sort_keys=True))
        receipt = {"mode": mode, "facts": facts}
        if os.environ.get("THESEUS_REVIEWER_TRACE") == "1":
            receipt["telemetry"] = finish_attempt(recorder, row, mode=mode, mock=True)
            print(json.dumps(receipt["telemetry"], sort_keys=True))
        receipts.append(receipt)
    destination = ROOT / "ci-smoke-receipt/bounded-keyless.json"
    destination.parent.mkdir(exist_ok=True)
    destination.write_text(json.dumps(receipts, indent=2) + "\n")
    print("BOUNDED_KEYLESS_PASS")


if __name__ == "__main__":
    main(str(Path(sys.argv[1]).resolve()))
