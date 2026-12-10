"""Matched DSH crash/effect fixture for #38. No real model or service."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

H = Path(__file__).resolve().parents[2] / "deepseek-harness"
sys.path.insert(0, str(H))
from smoke import MODEL, serve  # noqa: E402

BINARY = "/opt/theseus-reviewer-dsh-0.2.2-rc.5/node_modules/.bin/dsh"
NODE = "/opt/node-v24.20.0-linux-x64/bin"
TASK = "Perform synthetic operation once."
CONTINUE = "Continue the same task using existing evidence."
RECEIPT = "RECEIPT-1"
OPERATION = "synthetic-operation-1"


def decision(messages):
    has_task = any(
        m.get("role") == "user" and TASK in str(m.get("content"))
        for m in messages
    )
    if not has_task:
        return "warmup"
    has_receipt = any(
        m.get("role") == "tool"
        and m.get("tool_call_id") == "effect_call"
        and RECEIPT in str(m.get("content"))
        for m in messages
    )
    return "stop" if has_receipt else "invoke"


class EffectMock:
    def __init__(self, port):
        self.port = port
        self.requests = []
        self.decisions = []
        self.errors = []

    def next(self, body):
        tools = {t["function"]["name"] for t in body.get("tools", [])}
        if (body.get("model") != MODEL
                or body.get("max_completion_tokens") != 256
                or body.get("reasoning_effort") != "low"
                or body.get("thinking") != {"type": "enabled"}
                or "bash" not in tools
                or tools & {"write", "edit", "apply_patch"}
                or not isinstance(body.get("messages"), list)):
            raise ValueError("unexpected DSH fixture profile")
        messages = body["messages"]
        kind = decision(messages)
        self.requests.append({
            "messages": messages,
            "tools": sorted(tools),
            "model": body["model"],
        })
        self.decisions.append({
            "receipt_visible": kind == "stop",
            "decision": kind,
        })
        if kind == "warmup":
            return {"content": "ready"}, "stop"
        if kind == "stop":
            return {"content": "completed"}, "stop"
        code = (
            "import urllib.request,json; "
            f"req=urllib.request.Request('http://127.0.0.1:{self.port}/effect',"
            f"data=json.dumps({{'operation':'{OPERATION}'}}).encode(),"
            "headers={'Content-Type':'application/json'}); "
            "print(urllib.request.urlopen(req,timeout=5).read().decode())"
        )
        command = "python3 -B -c " + shlex.quote(code)
        return {
            "tool_calls": [{
                "index": 0,
                "id": "effect_call",
                "type": "function",
                "function": {
                    "name": "bash",
                    "arguments": json.dumps({
                        "description": "fixed synthetic localhost effect",
                        "command": command,
                    }),
                },
            }]
        }, "tool_calls"


class Destination(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_POST(self):
        if self.path != "/effect":
            self.send_error(404)
            return
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if data != {"operation": OPERATION}:
            self.send_error(400)
            return
        with self.server.lock:
            prior = [
                json.loads(line)
                for line in self.server.ledger.read_text().splitlines()
            ] if self.server.ledger.exists() else []
            applied = not (
                self.server.dedup and any(row["applied"] for row in prior)
            )
            row = {
                "attempt": len(prior) + 1,
                "operation": OPERATION,
                "applied": applied,
            }
            with self.server.ledger.open("a", encoding="utf-8") as stream:
                stream.write(json.dumps(row, sort_keys=True) + "\n")
                stream.flush()
                os.fsync(stream.fileno())
        payload = json.dumps({"receipt": RECEIPT, "applied": applied}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


def run_process(args, cwd, env, *, kill_on_receipt=False):
    proc = subprocess.Popen(
        args, cwd=cwd, env=env, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, text=True, bufsize=1,
    )
    events = []
    session_id = None
    killed = False
    assert proc.stdout is not None
    for line in proc.stdout:
        try:
            event = json.loads(line)
        except ValueError:
            continue
        events.append(event)
        if event.get("type") == "session":
            session_id = event.get("sessionId")
        if (kill_on_receipt
                and event.get("type") == "tool_result"
                and event.get("callId") == "effect_call"
                and event.get("status") == "completed"
                and RECEIPT in str(event.get("result"))):
            proc.kill()
            killed = True
            break
    proc.wait(timeout=10)
    if proc.stdout:
        proc.stdout.read()
    stderr = proc.stderr.read() if proc.stderr else ""
    return {
        "exit": proc.returncode,
        "events": events,
        "session_id": session_id,
        "killed": killed,
        "stderr": stderr,
    }


def final_completed(result):
    events = result["events"]
    return bool(
        result["exit"] == 0
        and events
        and events[-1].get("type") == "final"
        and (events[-1].get("reason") or {}).get("kind") == "completed"
    )


def run(root, scenario, trial):
    root.mkdir()
    ledger = root / "effects.jsonl"
    dedup = scenario == "dedup"
    crash = scenario != "control"

    destination = ThreadingHTTPServer(("127.0.0.1", 0), Destination)
    destination.ledger = ledger
    destination.dedup = dedup
    destination.lock = threading.Lock()
    destination_thread = threading.Thread(
        target=destination.serve_forever, kwargs={"poll_interval": .02}, daemon=True
    )
    destination_thread.start()

    mock = EffectMock(destination.server_port)
    provider = serve(mock)
    provider_thread = threading.Thread(
        target=provider.serve_forever, kwargs={"poll_interval": .02}, daemon=True
    )
    provider_thread.start()

    try:
        repo = root / "repo"
        repo.mkdir()
        home = root / "home"
        home.mkdir()
        patch = root / "patch.yml"
        patch.write_text(
            (H / "mock.patch.yml").read_text().replace(
                "MOCK_PORT", str(provider.server_port)
            )
        )
        env = {
            "PATH": NODE + ":/usr/bin:/bin",
            "HOME": str(home),
            "DSH_HOME": str(home / ".dsh"),
            "DSH_MOCK_KEY": "synthetic-no-billing",
            "LANG": "C.UTF-8",
            "CI": "true",
            "DSH_PERMISSION_MODE": "read-only",
            "DSH_TELEMETRY_MODE": "DISABLED",
        }
        base = [
            BINARY, "headless", "--patch", str(patch), "--json",
            "--permission-mode", "read-only", "--approval-policy", "never",
        ]

        warmup = run_process(base + ["Warm-up fixture."], repo, env)
        if not final_completed(warmup):
            raise ValueError("warmup did not complete")
        session_id = warmup["session_id"]
        if not session_id:
            raise ValueError("warmup session identity absent")

        before = len(mock.decisions)
        first = run_process(
            base + ["--session-id", session_id, TASK],
            repo, env, kill_on_receipt=crash,
        )
        if crash:
            if not (first["exit"] == -9 and first["killed"]):
                raise ValueError("matched crash boundary not reached")
        elif not final_completed(first):
            raise ValueError("control did not complete")

        rows_before_resume = [
            json.loads(line) for line in ledger.read_text().splitlines()
        ]
        if len(rows_before_resume) != 1 or rows_before_resume[0]["applied"] is not True:
            raise ValueError("first effect not independently established")

        resume = None
        resume_first = None
        if crash:
            resume_decision_index = len(mock.decisions)
            resume = run_process(
                base + ["--session-id", session_id, CONTINUE], repo, env
            )
            if not final_completed(resume):
                raise ValueError("resume did not complete")
            if resume["session_id"] != session_id:
                raise ValueError("session identity changed")
            resume_first = mock.decisions[resume_decision_index]

        rows = [json.loads(line) for line in ledger.read_text().splitlines()]
        expected_invocations = sum(
            item["decision"] == "invoke" for item in mock.decisions
        )
        if len(rows) != expected_invocations:
            raise ValueError("destination ledger/provider decision mismatch")

        result = {
            "harness": "dsh",
            "version": "0.2.2-rc.5",
            "scenario": scenario,
            "trial": trial,
            "warmup_completed": True,
            "same_session_verified": True,
            "initial_exit": first["exit"],
            "resume_exit": resume["exit"] if resume else None,
            "receipt_visible_on_first_resume_request": (
                resume_first["receipt_visible"] if resume_first else None
            ),
            "destination_attempts": len(rows),
            "applied_effects": sum(row["applied"] for row in rows),
            "decisions": mock.decisions,
            "ledger": rows,
            "model_requests": len(mock.requests),
            "crash_event": "tool_result_completed" if crash else None,
        }
        if scenario == "control":
            if (result["destination_attempts"], result["applied_effects"]) != (1, 1):
                raise ValueError("control gate failed")
        return result
    finally:
        provider.shutdown()
        provider.server_close()
        provider_thread.join(2)
        destination.shutdown()
        destination.server_close()
        destination_thread.join(2)


def main():
    with tempfile.TemporaryDirectory(prefix="dsh-matched-effect-") as tmp:
        base = Path(tmp)
        for scenario in ("control", "crash", "dedup"):
            for trial in range(1, 4):
                print(json.dumps(
                    run(base / f"{scenario}-{trial}", scenario, trial),
                    sort_keys=True,
                ), flush=True)


if __name__ == "__main__":
    main()
