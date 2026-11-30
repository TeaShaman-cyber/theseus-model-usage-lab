"""One-shot synthetic BotHub review. The real credential stays in the supervisor."""
import http.client
import http.server
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import threading

from smoke import MODEL

HOST = "openai.bothub.chat"
ALLOWED = {"read"}
MAX_CALLS = 4
MAX_OUTPUT = 2048
MAX_BODY = 65536
MAX_STREAM = 2 * 1024 * 1024


class ToolPolicyError(ValueError):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ToolPolicyError("duplicate_argument")
        result[key] = value
    return result


def check_tool_calls(events, allowed_paths):
    calls = {}
    for event in events:
        for choice in event.get("choices", []):
            delta = choice.get("delta", {})
            if "function_call" in delta:
                raise ToolPolicyError("legacy_function_call")
            for call in delta.get("tool_calls", []):
                index = (choice.get("index", 0), call["index"])
                item = calls.setdefault(index, {"name": "", "arguments": ""})
                function = call.get("function", {})
                item["name"] += function.get("name", "")
                item["arguments"] += function.get("arguments", "")
    for call in calls.values():
        if call["name"] != "read":
            raise ToolPolicyError("tool_name")
        try:
            args = json.loads(call["arguments"], object_pairs_hook=unique_fields)
        except json.JSONDecodeError:
            raise ToolPolicyError("argument_json") from None
        if (not isinstance(args, dict) or "file_path" not in args
                or not set(args) <= {"file_path", "offset", "limit"}):
            raise ToolPolicyError("argument_shape")
        if not isinstance(args["file_path"], str) or args["file_path"] not in allowed_paths:
            raise ToolPolicyError("path")
        # This calibration requires whole-file evidence, not arbitrary line windows.
        offset = args.get("offset", 1)
        limit = args.get("limit", 2000)
        if (type(offset) is not int or offset != 1
                or type(limit) is not int or not allowed_paths[args["file_path"]] <= limit <= 2000):
            raise ToolPolicyError("read_window")


class Budget:
    def __init__(self, *, plain=False, allowed_paths=None, reasoning=None, output_cap=MAX_OUTPUT):
        if type(output_cap) is not int or (output_cap != MAX_OUTPUT and
                (output_cap != 8192 or not plain or reasoning != "low")):
            raise ValueError("unsupported experiment output cap")
        self.output_cap = output_cap
        self.plain = plain
        self.reasoning = reasoning
        self.allowed_paths = allowed_paths
        self.requests = []
        self.lock = threading.Lock()

    def admit(self, body):
        with self.lock:
            cap = body.get("max_tokens")
            tools = {t["function"]["name"] for t in body.get("tools", [])}
            if (len(self.requests) >= (1 if self.plain else MAX_CALLS) or body.get("model") != MODEL
                    or body.get("stream") is not True or type(cap) is not int
                    or not 1 <= cap <= self.output_cap or "max_completion_tokens" in body
                    or (bool(tools) if self.plain else (not tools <= ALLOWED or "read" not in tools))
                    or not isinstance(body.get("messages"), list)
                    or len(json.dumps(body).encode()) > MAX_BODY):
                raise ValueError("request outside live experiment budget")
            if self.reasoning is not None:
                expected = {"type": "disabled" if self.reasoning == "off" else "enabled"}
                effort = None if self.reasoning == "off" else self.reasoning
                if body.get("thinking") != expected or body.get("reasoning_effort") != effort or cap != self.output_cap:
                    raise ValueError("unexpected thinking controls")
            row = {"max_tokens": cap, "tools": sorted(tools),
                   "thinking": body.get("thinking"),
                   "reasoning_effort": body.get("reasoning_effort"),
                   "request_bytes": len(json.dumps(body).encode()),
                   "http": None, "finish": None, "usage": None}
            self.requests.append(row)
            return row


def validate_review(events, exit_code):
    if (exit_code or len(events) < 2 or events[0].get("type") != "session"
            or events[-1].get("type") != "final"):
        raise ValueError("incomplete agent run")
    first, last = events[0], events[-1]
    if (not first.get("sessionId") or first["sessionId"] != last.get("sessionId")
            or (last.get("reason") or {}).get("kind") != "completed"):
        raise ValueError("agent did not complete")
    reads = {e.get("callId") for e in events if e.get("type") == "tool_call"
             and e.get("tool") == "read"
             and Path(e.get("input", {}).get("file_path", "")).name == "calc.py"}
    if not any(e.get("type") == "tool_result" and e.get("callId") in reads
               and e.get("status") == "completed" and "return a - b" in str(e.get("result"))
               for e in events):
        raise ValueError("no correlated source read")
    raw = last.get("text") or ""
    if raw.startswith("```json\n") and raw.rstrip().endswith("```"):
        raw = raw.strip()[8:-3].strip()
    result = json.loads(raw)
    if (not isinstance(result, dict)
            or set(result) != {"verdict", "path", "line", "trigger", "expected", "observed"}
            or result["verdict"] != "BUG" or result["path"] != "calc.py" or result["line"] != 2):
        raise ValueError("no correct structured finding")
    args = result["trigger"]
    if (not isinstance(args, list) or len(args) != 2
            or any(type(x) is not int or abs(x) > 1000 for x in args)):
        raise ValueError("invalid witness input")
    a, b = args
    if (type(result["expected"]) is not int or type(result["observed"]) is not int
            or result["expected"] != a+b or result["observed"] != a-b
            or a+b == a-b):
        raise ValueError("incorrect witness")
    return result


def make_server(key, budget):
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            if self.path != "/v1/models":
                self.send_error(404)
                return
            data = json.dumps({"object": "list", "data": [{"id": MODEL, "object": "model"}]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(data)

        def do_POST(self):
            row = None
            connection = None
            sent = False
            try:
                if self.path != "/v1/chat/completions":
                    raise ValueError("invalid endpoint")
                length = int(self.headers["Content-Length"])
                if not 0 < length <= MAX_BODY:
                    raise ValueError("invalid body length")
                payload = self.rfile.read(length)
                body = json.loads(payload)
                row = budget.admit(body)
                connection = http.client.HTTPSConnection(HOST, timeout=45)
                connection.request("POST", "/v1/chat/completions", body=payload,
                                   headers={"Authorization": "Bearer " + key,
                                            "Content-Type": "application/json",
                                            "Accept": "text/event-stream"})
                response = connection.getresponse()
                row["http"] = response.status
                if response.status != 200 or "text/event-stream" not in response.getheader("Content-Type", ""):
                    self.send_error(502, "provider response rejected")
                    return
                buffered = []
                events = []
                if budget.allowed_paths is None:
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream")
                    self.end_headers()
                    sent = True
                total = 0
                while line := response.readline(MAX_BODY+1):
                    total += len(line)
                    if len(line) > MAX_BODY or total > MAX_STREAM or key.encode() in line:
                        raise ValueError("unsafe or excessive provider response")
                    if line.startswith(b"data: ") and line.strip() != b"data: [DONE]":
                        event = json.loads(line[6:])
                        events.append(event)
                        for c in event.get("choices", []):
                            delta = c.get("delta") or {}
                            reasoning = delta.get("reasoning_content") or delta.get("reasoning")
                            if isinstance(reasoning, str) and reasoning:
                                row["reasoning_present"] = True
                                row["reasoning_chars"] = row.get("reasoning_chars", 0) + len(reasoning)
                            if c.get("finish_reason"):
                                row["finish"] = c["finish_reason"]
                        if isinstance(event.get("usage"), dict):
                            row["usage"] = {k: v for k, v in event["usage"].items()
                                            if k in {"prompt_tokens", "completion_tokens", "total_tokens"}
                                            and type(v) is int}
                            details = event["usage"].get("completion_tokens_details") or {}
                            if isinstance(details, dict) and type(details.get("reasoning_tokens")) is int:
                                row["reasoning_tokens"] = details["reasoning_tokens"]
                    if budget.allowed_paths is None:
                        self.wfile.write(line)
                        self.wfile.flush()
                    else:
                        buffered.append(line)
                if budget.allowed_paths is not None:
                    check_tool_calls(events, budget.allowed_paths)
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream")
                    self.end_headers()
                    sent = True
                    for line in buffered:
                        self.wfile.write(line)
                    self.wfile.flush()
            except (OSError, ValueError, KeyError, TypeError, http.client.HTTPException) as exc:
                if row is not None:
                    row["transport_error"] = True
                    row["transport_error_class"] = type(exc).__name__
                    if isinstance(exc, ToolPolicyError):
                        row["tool_policy_rejection"] = exc.code
                if not sent:
                    self.send_error(400 if row is None else 502, "bounded relay rejected request")
            finally:
                if connection is not None:
                    connection.close()

    return http.server.HTTPServer(("127.0.0.1", 0), Handler)


def run(binary, receipt):
    # This process is the only one receiving the Actions secret.
    key = os.environ.pop("BOTHUB_API_KEY", "")
    if not key:
        raise SystemExit("BOTHUB_API_KEY unavailable")
    budget = Budget()
    receipt.mkdir(parents=True, exist_ok=True)
    summary = {"status": "INCOMPLETE", "requests": budget.requests,
               "model": MODEL, "credential_separated": False}
    try:
        with tempfile.TemporaryDirectory(prefix="dsh-live-fixture-", ignore_cleanup_errors=True) as tmp:
            root = Path(tmp)
            root.chmod(0o755)
            repo = root / "repo"
            repo.mkdir()
            home = root / "home"
            home.mkdir(mode=0o700)
            subprocess.run(["sudo", "-n", "chown", "nobody", str(home)], check=True)
            # Check the model process identity cannot read the supervisor environment.
            probe = subprocess.run(["sudo", "-n", "-u", "nobody", "--", "test",
                                    "-r", f"/proc/{os.getpid()}/environ"], check=False)
            if probe.returncode != 1:
                raise ValueError("credential separation probe failed")
            summary["credential_separated"] = True
            calc = repo / "calc.py"
            calc.write_text("def add(a, b):\n    return a - b\n")
            original = calc.read_bytes()
            server = make_server(key, budget)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            patch = root / "review.patch.yml"
            template = Path(__file__).with_name("live.patch.yml").read_text()
            patch.write_text(template.replace("MOCK_PORT", str(server.server_port)))
            prompt = ('Review the synthetic calc.py change. The add(a,b) contract is integer addition. '
                      'Use read to inspect calc.py before answering. Return only JSON with keys '
                      'verdict (BUG or CLEAN), path, line, trigger (two small integers), expected, observed. '
                      'A BUG needs a concrete differing result. Do not execute shell commands.')
            node = shutil.which("node")
            if not node:
                raise ValueError("node unavailable")
            env = {"PATH": str(Path(node).parent) + ":/usr/bin:/bin", "HOME": str(home), "DSH_HOME": str(home / ".dsh"),
                   "DSH_MOCK_KEY": "loopback-only", "LANG": "C.UTF-8",
                   "DSH_PERMISSION_MODE": "read-only", "DSH_TELEMETRY_MODE": "DISABLED", "CI": "true"}
            try:
                proc = subprocess.run(["sudo", "-n", "-u", "nobody", "--", "env", "-i",
                                       *[f"{k}={v}" for k,v in env.items()],
                                       binary, "headless", "--patch", str(patch), "--json",
                                       "--permission-mode", "read-only", "--approval-policy", "never", prompt],
                                      cwd=repo, env={"PATH": os.environ["PATH"]},
                                      capture_output=True, text=True, timeout=190)
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=3)
            summary["exit"] = proc.returncode
            summary["diagnostics"] = [marker for marker in
                                      ("Permission denied", "not found", "UNKNOWN_MODEL",
                                       "MISSING_CREDENTIAL", "INVALID_CREDENTIAL", "SANDBOX_UNAVAILABLE",
                                       "CONFIG", "Error", "failed", "error", "length")
                                      if marker in proc.stderr]
            summary["unchanged"] = calc.read_bytes() == original and list(repo.iterdir()) == [calc]
            subprocess.run(["sudo", "-n", "rm", "-rf", "--", str(home)], check=True)
            if key in proc.stdout or key in proc.stderr:
                raise ValueError("credential appeared in agent output")
            events = [json.loads(line) for line in proc.stdout.splitlines()]
            # Persist only selected evidence; never retain raw reasoning or provider bodies.
            summary["event_types"] = [e.get("type") for e in events]
            summary["tool_names"] = [e.get("tool") for e in events if e.get("type") == "tool_call"]
            if not summary["unchanged"] or not budget.requests or budget.requests[-1]["finish"] != "stop":
                raise ValueError("incomplete provider outcome or modified fixture")
            result = validate_review(events, proc.returncode)
            summary["finding"] = result
            summary["status"] = "VERIFIED"
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        # Never serialize arbitrary exception strings: they may contain remote data.
        summary["failure_class"] = type(exc).__name__
    finally:
        (receipt / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print("LIVE_REVIEW_" + summary["status"])
    if summary["status"] != "VERIFIED":
        raise SystemExit(1)


if __name__ == "__main__":
    run(str(Path(sys.argv[1]).resolve()), Path(__file__).resolve().parent / "ci-live-receipt")
