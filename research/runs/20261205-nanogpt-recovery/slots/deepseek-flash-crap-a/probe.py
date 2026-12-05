"""One fixed ordinary grouping review; retain final response and measurements only."""
from contextlib import ExitStack
import gzip
import hashlib
import http.client
import json
from pathlib import Path
import time

from network_deadline import DeadlineExpired, DeadlineReader, NetworkDeadlines, ResponseWindow
from response_journal import final_content
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from http_error import summarize
from stream_evidence import StreamEvidence, read_sse

ROOT = Path(__file__).resolve().parent
PLAN_SHA = "c7e96e7eaa330d8db235592349af76062af1bb8fd23c33c9d0d9f69fd9cc7704"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write_new(path, value):
    with path.open("x") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


class CapturedReader:
    def __init__(self, reader, capture):
        self.reader = reader
        self.capture = capture
    def readline(self, limit):
        data = self.reader.readline(limit)
        self.capture.write(data)
        return data


def collect(reader, row, elapsed):
    evidence = StreamEvidence(row)
    events = []
    for _, event in read_sse(reader, evidence, max_stream=32 * 1024 * 1024):
        if event is not None:
            row.setdefault("first_event_seconds", round(elapsed(), 3))
            events.append(event)
    row["stream_done"] = evidence.done
    if not evidence.done or row.get("finish") != "stop" or evidence.proposed:
        raise ValueError("not a complete no-tool response")
    content = final_content(events)
    row.update(final_content=content, final_sha256=sha(content.encode()), complete=True)


def valid_schema(content):
    try:
        data = json.loads(content)
    except (ValueError, TypeError):
        return False
    return (isinstance(data, dict) and set(data) == {"findings", "assessment"}
            and isinstance(data["findings"], list) and isinstance(data["assessment"], str)
            and all(isinstance(f, dict) and set(f) ==
                    {"file", "line", "kind", "claim", "evidence", "qa_known"}
                    and type(f["line"]) is int and type(f["qa_known"]) is bool
                    and all(isinstance(f[k], str) for k in ("file", "kind", "claim", "evidence"))
                    for f in data["findings"]))


def main():
    raw = (ROOT / "plan.json").read_bytes()
    if sha(raw) != PLAN_SHA:
        raise ValueError("frozen plan mismatch")
    plan = json.loads(raw)
    req = plan["request"]
    wire = req["wire"]
    payload = json.dumps(wire, ensure_ascii=False, separators=(",", ":")).encode()
    if (sha(payload) != req["wire_sha256"]
            or sha(wire["messages"][0]["content"].encode()) != req["prompt_sha256"]
            or wire["model"] != "deepseek/deepseek-v4.1-flash-1017:thinking"
            or wire["stream"] is not True or "tools" in wire):
        raise ValueError("request identity mismatch")
    admission = json.loads((ROOT / "admission.json").read_text())
    if admission != {"plan_sha256": PLAN_SHA, "wire_sha256": req["wire_sha256"],
                     "status": "RESERVED_ONE_ATTEMPT"}:
        raise ValueError("admission mismatch")
    if (ROOT / "result.json").exists():
        raise ValueError("already recorded")
    write_new(ROOT / "dispatch.json", {"plan_sha256": PLAN_SHA, "wire_sha256": req["wire_sha256"],
                                       "status": "ATTEMPT_ENTERED"})
    row = {k: req[k] for k in ("id", "wire_sha256", "prompt_sha256", "source_sha256")}
    row.update(http=None, complete=False, usage=None, schema_valid=False, phase="dispatch")
    start = time.monotonic()
    def elapsed():
        return time.monotonic() - start
    try:
        with ExitStack() as stack:
            conn = http.client.HTTPSConnection("nanogpt.int.exe.xyz", timeout=1920)
            stack.callback(conn.close)
            window = ResponseWindow(NetworkDeadlines(120, 1800, 1920))
            conn.request("POST", "/api/v1/chat/completions", body=payload,
                         headers={"Content-Type": "application/json", "Accept": "text/event-stream"})
            row["phase"] = "headers"
            response = window.headers(conn, stack)
            row.update(http=response.status, header_seconds=round(elapsed(), 3))
            if response.status != 200:
                with window.body() as check:
                    raw_error = response.read(8193)
                    check()
                row.update(summarize(raw_error))
                row["error_body_truncated"] = len(raw_error)>8192
            if response.status != 200 or "text/event-stream" not in response.getheader("Content-Type", ""):
                raise ValueError("provider response not accepted")
            row["phase"] = "body"
            with window.body() as check:
                with gzip.open(ROOT / "provider-response.sse.gz", "xb") as capture:
                    collect(CapturedReader(DeadlineReader(response, check), capture), row, elapsed)
            row["schema_valid"] = valid_schema(row["final_content"])
            row["phase"] = "finished"
    except (OSError, ValueError, KeyError, TypeError, http.client.HTTPException) as exc:
        row.update(complete=False, error=type(exc).__name__)
        if isinstance(exc, DeadlineExpired):
            row["deadline_kind"] = exc.kind
        row.pop("final_content", None)
        row.pop("final_sha256", None)
    capture = ROOT / "provider-response.sse.gz"
    if capture.exists():
        row["capture_sha256"] = sha(capture.read_bytes())
        row["response_sha256"] = sha(gzip.decompress(capture.read_bytes()))
    row["seconds"] = round(elapsed(), 3)
    row["status"] = "COMPLETE" if row["complete"] else "INCOMPLETE"
    write_new(ROOT / "result.json", row)
    print(json.dumps(row, ensure_ascii=False))


if __name__ == "__main__":
    main()
