"""Small retrospective calibration, not a whole-PR review benchmark."""
import hashlib
import http.client
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from contextlib import contextmanager

from live import Budget, MODEL, make_server
from reviewer_telemetry import optional_recorder, finish_attempt

ROOT = Path(__file__).resolve().parent
RECEIPT = Path(__file__).resolve().parent / "ci-live-receipt"
WORKFLOW_PATH = "reviewer-qa.yml"
CHECKER_PATH = "tools/dev/specd-check"
HASHES = {
    "a": "e3c67239db78459d7f4cf783d9ce4123563367461edf4e1f24e00b3db98261e9",
    "b": "3735fcc7dd0d40c8e8a1ae7f858738dee89655f6e58cb557421f8b0ab7b04dcc",
}
PROMPT = (
    "Review the workflow reviewer-qa.yml together with tools/dev/specd-check. "
    "Contract: native specification validation and exact diff coverage must run for "
    "pull_request, push and workflow_dispatch; a valid git merge-base HEAD origin/main "
    "is available. Inspect concrete behavior, not style. "
    "Return only JSON: {\"verdict\":\"BUG or CLEAN\",\"findings\":["
    "{\"line\":positive integer in reviewer-qa.yml,\"trigger\":\"concrete scenario\","
    "\"expected\":\"expected behavior\",\"observed\":\"actual behavior\"}]}. "
    "Use empty findings for CLEAN. At most three findings. "
    "Do not execute the workflow or shell commands."
)


def source_case(case):
    if case not in HASHES:
        raise ValueError("unknown fixture")
    data = (ROOT / "fixtures" / (case + ".yml")).read_bytes()
    if hashlib.sha256(data).hexdigest() != HASHES[case]:
        raise ValueError("fixture identity mismatch")
    return data.decode()


class ReviewValidationError(ValueError):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def parse_review(text):
    raw = text.strip()
    if raw.startswith("```json\n") and raw.endswith("```"):
        raw = raw[8:-3].strip()
    try:
        x = json.loads(raw)
    except json.JSONDecodeError:
        raise ReviewValidationError("json") from None
    if not isinstance(x, dict) or set(x) != {"verdict", "findings"}:
        raise ReviewValidationError("shape")
    findings = x["findings"]
    if (x["verdict"] not in ("BUG", "CLEAN") or not isinstance(findings, list)
            or len(findings) > 3 or bool(findings) != (x["verdict"] == "BUG")):
        raise ReviewValidationError("verdict")
    for f in findings:
        if (not isinstance(f, dict) or set(f) != {"line", "trigger", "expected", "observed"}
                or type(f["line"]) is not int or f["line"] < 1
                or any(not isinstance(f[k], str) or not 0 < len(f[k].strip()) <= 1500
                       for k in ("trigger", "expected", "observed"))):
            raise ReviewValidationError("finding")
    return x


@contextmanager
def relay(key, budget):
    server = make_server(key, budget)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server.server_port
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


def plain(port, source, checker, *, prompt=None, reasoning="off", output_cap=2048):
    payload = {"model": MODEL, "stream": True, "max_tokens": output_cap,
               "thinking": {"type": "disabled"}, "stream_options": {"include_usage": True},
               "messages": [{"role": "user", "content": prompt if prompt is not None else
                             PROMPT + "\nreviewer-qa.yml:\n" + source + "\ntools/dev/specd-check:\n" + checker}]}
    if reasoning != "off":
        payload.update(thinking={"type": "enabled"}, reasoning_effort=reasoning)
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=120)
    try:
        conn.request("POST", "/v1/chat/completions", json.dumps(payload),
                     {"Content-Type": "application/json"})
        res = conn.getresponse()
        if res.status != 200:
            raise ValueError("plain transport failed")
        parts = []
        done = False
        for line in res:
            if line.strip() == b"data: [DONE]":
                done = True
                break
            if line.startswith(b"data: "):
                event = json.loads(line[6:])
                for c in event.get("choices", []):
                    parts.append(c.get("delta", {}).get("content") or "")
        if not done:
            raise ValueError("incomplete provider stream")
        return "".join(parts), []
    finally:
        conn.close()


def project_events(events):
    calls = {e.get("callId"): e for e in events if e.get("type") == "tool_call"}
    rows = []
    markers = {WORKFLOW_PATH: "workflow_dispatch", "specd-check": "check-diff.py"}
    for e in events:
        if e.get("type") != "tool_result":
            continue
        call = calls.get(e.get("callId"), {})
        tool = call.get("tool")
        name = Path(call.get("input", {}).get("file_path", "")).name
        marker = markers.get(name)
        rows.append({"tool": tool if tool in {"read", "grep", "glob"} else "OTHER",
                     "file": name if marker else "OTHER",
                     "status": e.get("status") if e.get("status") in {"completed", "error"} else "OTHER",
                     "matched": bool(tool == "read" and marker and marker in str(e.get("result")))})
    return rows


def agent(binary, port, source, checker, trace, *, packet=None, reasoning="off", output_cap=2048, observer=None):
    with tempfile.TemporaryDirectory(prefix="dsh-historical-", ignore_cleanup_errors=True) as tmp:
        root = Path(tmp)
        root.chmod(0o755)
        repo = root / "repo"
        repo.mkdir()
        (repo / WORKFLOW_PATH).write_text(source)
        (repo / "tools/dev").mkdir(parents=True)
        (repo / CHECKER_PATH).write_text(checker)
        # Public fixture only: the isolated native UID must traverse and read it
        # even when the supervisor uses a private umask for its evidence files.
        for directory in (repo, repo / "tools", repo / "tools/dev"):
            directory.chmod(0o755)
        for fixture in (repo / WORKFLOW_PATH, repo / CHECKER_PATH):
            fixture.chmod(0o644)
        home = root / "home"
        home.mkdir(mode=0o700)
        subprocess.run(["sudo", "-n", "chown", "nobody", str(home)], check=True)
        patch = root / "review.patch.yml"
        profile = (ROOT / "live.patch.yml").read_text().replace("MOCK_PORT", str(port))
        if packet is not None:
            profile = profile.replace("    read: true", "    read: false")
        if reasoning != "off":
            profile = profile.replace('reasoning: "off"', "reasoning: " + reasoning)
            profile = profile.replace("thinkingFormat: deepseek", "thinkingFormat: deepseek\n          supportsReasoningEffort: true")
        profile = profile.replace("maxTokens: 2048", f"maxTokens: {output_cap}")
        patch.write_text(profile)
        patch.chmod(0o644)
        node = shutil.which("node")
        env = {"PATH": str(Path(node).parent) + ":/usr/bin:/bin", "HOME": str(home),
               "DSH_HOME": str(home / ".dsh"), "DSH_MOCK_KEY": "loopback-only",
               "LANG": "C.UTF-8", "DSH_PERMISSION_MODE": "read-only",
               "DSH_TELEMETRY_MODE": "DISABLED", "CI": "true"}
        try:
            execute = observer.run if observer else subprocess.run
            options = {} if observer else {"capture_output": True, "text": True}
            proc = execute(["sudo", "-n", "-u", "nobody", "--", "env", "-i",
                                   *[f"{k}={v}" for k, v in env.items()], binary, "headless",
                                   "--patch", str(patch), "--json", "--permission-mode",
                                   "read-only", "--approval-policy", "never",
                                   packet if packet is not None else PROMPT + " Read reviewer-qa.yml and tools/dev/specd-check once each, using their exact relative paths with read. Then immediately return the final JSON; do not search or reread."],
                                  cwd=repo, env={"PATH": os.environ["PATH"]},
                                  timeout=190, **options)
        finally:
            # Remove only the task-created home owned by the child UID.
            subprocess.run(["sudo", "-n", "rm", "-rf", "--", str(home)], check=True)
        result = collect_agent_result(proc, trace)
        if ((repo / WORKFLOW_PATH).read_text() != source
                or (repo / CHECKER_PATH).read_text() != checker):
            raise ValueError("fixture changed")
        return result


def collect_agent_result(proc, trace):
    trace["exit"] = proc.returncode
    events = [json.loads(line) for line in proc.stdout.splitlines()]
    trace["events"] = project_events(events)
    trace["terminal_kind"] = ((events[-1].get("reason") or {}).get("kind")
                              if events and events[-1].get("type") == "final" else None)
    if proc.returncode:
        raise ValueError("agent exit not zero")
    if (not events or events[0].get("type") != "session"
            or events[-1].get("type") != "final"
            or not events[0].get("sessionId")
            or events[0].get("sessionId") != events[-1].get("sessionId")
            or (events[-1].get("reason") or {}).get("kind") != "completed"):
        raise ValueError("incomplete agent")
    reads = [r["file"] for r in trace["events"] if r["matched"] and r["status"] == "completed"]
    return events[-1].get("text") or "", sorted(set(reads))


def run(binary):
    key = os.environ.pop("BOTHUB_API_KEY", "")
    if not key:
        raise SystemExit("missing secret")
    probe = subprocess.run(["sudo", "-n", "-u", "nobody", "--", "test",
                            "-r", f"/proc/{os.getpid()}/environ"], check=False)
    if probe.returncode != 1:
        raise SystemExit("credential separation failed")
    checker = (ROOT / "fixtures/specd-check").read_text()
    RECEIPT.mkdir(parents=True, exist_ok=True)
    rows = []
    # Fixed interleaving; not enough cases to estimate variance.
    for case, arm in (("a", "plain"), ("b", "harness"), ("b", "plain"), ("a", "harness")):
        row, observer = run_case(binary, key, checker, case, arm)
        rows.append(row)
        save_attempt(rows, observer, RECEIPT / "historical.json")
        print(case, arm, row["status"], len(row["requests"]))
    if any(r["status"] != "COMPLETED" for r in rows):
        raise SystemExit(1)


def run_case(binary, key, checker, case, arm):
    source = source_case(case)
    observer = optional_recorder()
    budget = Budget(observer=observer, plain=arm == "plain", allowed_paths={WORKFLOW_PATH: len(source.splitlines()),
                                  CHECKER_PATH: len(checker.splitlines())} if arm == "harness" else {})
    row = {"case": case, "arm": arm, "source_sha256": HASHES[case],
           "status": "INCOMPLETE", "requests": budget.requests, "trace": {}}
    start = time.monotonic()
    try:
        with relay(key, budget) as port:
            raw, reads = plain(port, source, checker) if arm == "plain" else agent(binary, port, source, checker, row["trace"], observer=observer)
        if key in raw or not budget.requests or budget.requests[-1].get("outcome") != "stop":
            raise ValueError("unsafe or incomplete response")
        if arm == "harness" and set(reads) != {WORKFLOW_PATH, "specd-check"}:
            raise ReviewValidationError("missing_source_read")
        result = parse_review(raw)
        if any(f["line"] > len(source.splitlines()) for f in result["findings"]):
            raise ReviewValidationError("line_range")
        row.update(status="COMPLETED", review=result, reads=reads)
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError, http.client.HTTPException) as exc:
        row["failure_class"] = type(exc).__name__
        if isinstance(exc, ReviewValidationError):
            row["review_rejection"] = exc.code
    row["seconds"] = round(time.monotonic()-start, 3)
    return row, observer


def save_attempt(rows, observer, path):
    path.write_text(json.dumps(rows, indent=2)+"\n")
    if observer:
        row = rows[-1]
        row["telemetry"] = finish_attempt(observer, row, mode="direct" if row["arm"] == "plain" else "bounded")
        path.write_text(json.dumps(rows, indent=2)+"\n")


if __name__ == "__main__":
    run(str(Path(sys.argv[1]).resolve()))
