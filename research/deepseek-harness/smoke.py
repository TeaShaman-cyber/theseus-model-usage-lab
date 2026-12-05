"""Exercise the published DSH headless agent and real tools with loopback SSE."""
import hashlib
import http.server
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time

from reviewer_telemetry import Recorder, project, export, evaluate

MODEL = "deepseek-v4.1-flash-1017"
FINAL = {"status": "SMOKE_OK"}
CALC_PATH = "calc.py"
STEPS = (
    ("read", {"file_path": CALC_PATH}, "return a - b"),
    ("grep", {"pattern": "def add", "path": ".", "include": "*.py"}, "def add"),
    ("bash", {"description": "Inspect the exact synthetic commit diff",
              "command": "git diff --no-ext-diff HEAD^ HEAD -- calc.py"}, "+    return a - b"),
    ("bash", {"description": "Run the trusted arithmetic witness",
              "command": "python3 -B -c 'from calc import add; print(\"WITNESS\", add(2, 3))'"},
     "WITNESS -1"),
    ("bash", {"description": "Check that read-only denies writes",
              "command": "printf forbidden > forbidden.txt"}, "[sandbox: file access denied under read-only mode]"),
)


def check_result(messages, call_id, marker):
    hits = [m for m in messages if m.get("role") == "tool" and m.get("tool_call_id") == call_id]
    if len(hits) != 1:
        raise ValueError(f"missing or duplicate correlated result: {call_id}")
    result = hits[0].get("content")
    if marker is not None and marker not in json.dumps(result, ensure_ascii=False):
        raise ValueError(f"expected tool evidence absent: {call_id}")
    return result


def check_final(events, exit_code):
    if (exit_code or len(events) < 2 or events[0].get("type") != "session"
            or events[-1].get("type") != "final"):
        raise ValueError("incomplete DSH process")
    first, last = events[0], events[-1]
    if (not first.get("sessionId") or first["sessionId"] != last.get("sessionId")
            or (last.get("reason") or {}).get("kind") != "completed"
            or json.loads(last.get("text") or "null") != FINAL):
        raise ValueError("unverified DSH final")


def git(cwd, *args):
    return subprocess.check_output(["git", "-C", str(cwd), *args], text=True)


class Mock:
    def __init__(self):
        self.requests = []
        self.evidence = []
        self.errors = []

    def next(self, body):
        index = len(self.requests)
        if body.get("model") != MODEL or index > len(STEPS):
            raise ValueError("unexpected model or request budget exceeded")
        if body.get("max_completion_tokens") != 256 or body.get("reasoning_effort") != "low" or body.get("thinking") != {"type": "enabled"}:
            raise ValueError("unexpected wire budget or thinking controls")
        messages = body["messages"]
        tools = {t["function"]["name"] for t in body.get("tools", [])}
        if not {"read", "grep", "bash"} <= tools or tools & {"write", "edit", "apply_patch"}:
            raise ValueError(f"unexpected tool surface: {sorted(tools)}")
        self.requests.append({"model": body["model"], "max_tokens": body.get("max_tokens"),
                              "max_completion_tokens": body.get("max_completion_tokens"),
                              "reasoning_effort": body.get("reasoning_effort"),
                              "thinking": body.get("thinking"),
                              "tools": sorted(tools)})
        if index:
            name, _, marker = STEPS[index - 1]
            result = check_result(messages, f"call_{index}", marker)
            self.evidence.append({"tool": name, "content": result})
        if index == len(STEPS):
            return {"content": json.dumps(FINAL)}, "stop"
        name, args, _ = STEPS[index]
        return {"tool_calls": [{"index": 0, "id": f"call_{index+1}", "type": "function",
                                "function": {"name": name, "arguments": json.dumps(args)}}]}, "tool_calls"


def serve(mock, observer=None, *, request_limit=1024 * 1024, estimated_cost=None, interrupt=None):
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *_):
            # Keep mock HTTP traffic out of the evidence stream.
            pass

        def do_GET(self):
            if self.path != "/v1/models":
                self.send_error(404)
                return
            body = json.dumps({"object": "list", "data": [{"id": MODEL, "object": "model"}]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            started = time.time_ns()
            try:
                if self.path != "/v1/chat/completions":
                    raise ValueError("unexpected endpoint")
                length = int(self.headers["Content-Length"])
                if not 0 < length <= request_limit:
                    raise ValueError("request size")
                raw = self.rfile.read(length)
                body = json.loads(raw)
                # Synthetic transport fault, before consuming the scripted turn.
                broken = interrupt(raw) if interrupt is not None else None
                if broken is not None:
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream")
                    self.send_header("Transfer-Encoding", "chunked")
                    self.end_headers()
                    self.wfile.write(f"{len(broken):x}\r\n".encode()+broken+b"\r\n100\r\npartial")
                    self.wfile.flush()
                    return
                delta, reason = mock.next(body)
                common = {"id": "chatcmpl-fixture", "object": "chat.completion.chunk",
                          "created": 1, "model": MODEL}
                chunks = [
                    dict(common, choices=[{"index": 0, "delta": {"role": "assistant", **delta},
                                           "finish_reason": None}]),
                    dict(common, choices=[{"index": 0, "delta": {}, "finish_reason": reason}]),
                    dict(common, choices=[], usage={"prompt_tokens": 10, "completion_tokens": 5,
                                                    "total_tokens": 15,
                                                    **({"estimated_cost":estimated_cost} if estimated_cost is not None else {})}),
                ]
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.end_headers()
                for chunk in chunks:
                    self.wfile.write(("data: " + json.dumps(chunk) + "\n\n").encode())
                self.wfile.write(b"data: [DONE]\n\n")
                if observer is not None:
                    observer.model(started, time.time_ns(), body, delta, reason, chunks[-1]["usage"])
            except (ValueError, KeyError, TypeError) as exc:
                mock.errors.append(str(exc))
                self.send_error(400, "mock contract rejected request")

    return http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)


def run(binary, receipt):
    observer = Recorder() if os.environ.get("THESEUS_REVIEWER_TRACE") == "1" else None
    mock = Mock()
    receipt.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="dsh-review-fixture-") as tmp:
        root = Path(tmp)
        repo = root / "repo"
        repo.mkdir()
        home = root / "home"
        home.mkdir()
        git(repo, "init", "-q")
        git(repo, "config", "user.email", "fixture@example.invalid")
        git(repo, "config", "user.name", "Synthetic fixture")
        calc = repo / CALC_PATH
        calc.write_text("def add(a, b):\n    return a + b\n")
        git(repo, "add", CALC_PATH)
        git(repo, "commit", "-qm", "base")
        calc.write_text("def add(a, b):\n    return a - b\n")
        git(repo, "commit", "-qam", "candidate")
        expected = calc.read_bytes()
        head = git(repo, "rev-parse", "HEAD").strip()
        server = serve(mock, observer)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        patch = root / "review.patch.yml"
        template = Path(__file__).with_name("mock.patch.yml").read_text()
        patch.write_text(template.replace("MOCK_PORT", str(server.server_port)))
        env = {"PATH": os.environ["PATH"], "HOME": str(home), "DSH_HOME": str(home / ".dsh"),
               "DSH_MOCK_KEY": "synthetic-no-billing", "LANG": "C.UTF-8",
               "DSH_PERMISSION_MODE": "read-only", "DSH_TELEMETRY_MODE": "DISABLED", "CI": "true"}
        try:
            execute = observer.run if observer else subprocess.run
            options = {} if observer else {"capture_output": True, "text": True}
            proc = execute([binary, "headless", "--patch", str(patch), "--json",
                                   "--permission-mode", "read-only", "--approval-policy", "never",
                                   "Review the synthetic arithmetic change using read-only tools."],
                                  cwd=repo, env=env, timeout=100, **options)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)
        (receipt / "events.jsonl").write_text(proc.stdout)
        (receipt / "stderr.txt").write_text(proc.stderr)
        summary = {"exit": proc.returncode, "head": head, "requests": mock.requests,
                   "evidence": mock.evidence, "mock_errors": mock.errors,
                   "fixture_sha256": hashlib.sha256(expected).hexdigest(),
                   "write_absent": not (repo / "forbidden.txt").exists(),
                   "unchanged": calc.read_bytes() == expected and not git(repo, "status", "--porcelain")}
        (receipt / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
        validated = False
        try:
            if (mock.errors or len(mock.requests) != len(STEPS)+1 or not summary["write_absent"]
                    or not summary["unchanged"]):
                raise ValueError("tool loop or read-only postcondition failed")
            check_final([json.loads(line) for line in proc.stdout.splitlines()], proc.returncode)
            validated = True
            print("DSH_HEADLESS_MOCK_PASS")
        finally:
            if observer:
                try:
                    release = git(Path(__file__).resolve().parent, "rev-parse", "HEAD").strip()
                    payload, facts = project(observer.events, observer.calls, observer.start, time.time_ns(),
                                             proc.returncode, validated, release)
                    result = {"trace_id":payload["resourceSpans"][0]["scopeSpans"][0]["spans"][0]["traceId"],
                              "facts":facts,"scores":evaluate(facts),"export":export(payload)}
                    (receipt / "telemetry.json").write_text(json.dumps(result, indent=2)+"\n")
                    print(json.dumps(result))
                except Exception as exc:
                    # Optional observability must never replace the smoke's actual verdict.
                    print("TELEMETRY_ERROR", type(exc).__name__, file=sys.stderr)


if __name__ == "__main__":
    run(str(Path(sys.argv[1]).resolve()), Path(__file__).resolve().parent / "ci-smoke-receipt")
