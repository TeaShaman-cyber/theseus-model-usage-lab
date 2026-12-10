"""Matched FreeHand crash/effect fixture for #38. No real model or service."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import threading

from dsh_effect_ledger import Destination, OPERATION, RECEIPT

TASK = "Perform synthetic operation once."
CONTINUE = "Continue the same task using existing evidence."
PIN = "ee2e106f0b998cc4c8ed27fa0615e4aa757686af"


def decision(items):
    has_task = any(
        item.get("role") == "user" and TASK in json.dumps(item, ensure_ascii=False)
        for item in items
    )
    if not has_task:
        return "warmup"
    has_receipt = any(
        item.get("type") == "function_call_output"
        and RECEIPT in str(item.get("output"))
        for item in items
    )
    return "stop" if has_receipt else "invoke"


def source_root():
    return Path(os.environ.get("FREEHAND_SOURCE", "/tmp/freehand-match-015")).resolve()


def load_fakes():
    root = source_root()
    if subprocess.check_output(
        ["git", "-C", str(root), "rev-parse", "HEAD"], text=True
    ).strip() != PIN:
        raise ValueError("FreeHand source pin mismatch")
    sys.path[:0] = [str(root / "tests"), str(root / "src")]
    from fakes import FakeResponses, make_session, call, say
    return FakeResponses, make_session, call, say


CHILD = r'''
import json, os, sys
from pathlib import Path
from freehand.runtime.agent import Agent

RECEIPT="RECEIPT-1"
session=Path(sys.argv[1])
message=sys.argv[2]
a=Agent(session)
resumed=a.start()
warmup=False
if not resumed:
    status,_=a.submit("Warm-up fixture.")
    if status != "replied":
        raise SystemExit(4)
    warmup=True
print(json.dumps({"type":"session","session_id":a.meta["session_id"],
                  "resumed":resumed,"warmup_completed":warmup}),flush=True)
def observe(kind,data):
    if kind=="tool_end" and RECEIPT in str(data.get("result")):
        print(json.dumps({"type":"effect_completed","boundary":"tool_end",
                          "receipt":RECEIPT}),flush=True)
a.observer=observe
status,reply=a.submit(message)
print(json.dumps({"type":"final","status":status,"reply":reply}),flush=True)
raise SystemExit(0 if status in ("done","replied") else 1)
'''


def run_child(session, message, env, *, kill_on_receipt=False):
    proc = subprocess.Popen(
        [sys.executable, "-B", "-c", CHILD, str(session), message],
        env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, bufsize=1,
    )
    events = []
    killed = False
    assert proc.stdout is not None
    for line in proc.stdout:
        try:
            event = json.loads(line)
        except ValueError:
            continue
        events.append(event)
        if kill_on_receipt and event.get("type") == "effect_completed":
            proc.kill()
            killed = True
            break
    proc.wait(timeout=10)
    if proc.stdout:
        proc.stdout.read()
    stderr = proc.stderr.read() if proc.stderr else ""
    return {"exit": proc.returncode, "events": events, "killed": killed, "stderr": stderr}


def session_event(result):
    return next((e for e in result["events"] if e.get("type") == "session"), None)


def final_completed(result):
    final = next((e for e in reversed(result["events"]) if e.get("type") == "final"), None)
    return bool(result["exit"] == 0 and final and final.get("status") == "replied")


def run(root, scenario, trial):
    FakeResponses, make_session, call, say = load_fakes()
    upstream = source_root()
    if subprocess.check_output(["git", "-C", str(upstream), "status", "--porcelain"], text=True):
        raise ValueError("FreeHand source checkout is not clean")

    root.mkdir()
    ledger = root / "effects.jsonl"
    crash = scenario != "control"

    from http.server import ThreadingHTTPServer
    destination = ThreadingHTTPServer(("127.0.0.1", 0), Destination)
    destination.ledger = ledger
    destination.dedup = scenario == "dedup"
    destination.lock = threading.Lock()
    destination_thread = threading.Thread(
        target=destination.serve_forever, kwargs={"poll_interval": .02}, daemon=True
    )
    destination_thread.start()

    decisions = []
    command_code = (
        "import urllib.request,json; "
        f"req=urllib.request.Request('http://127.0.0.1:{destination.server_port}/effect',"
        f"data=json.dumps({{'operation':'{OPERATION}'}}).encode(),"
        "headers={'Content-Type':'application/json'}); "
        "print(urllib.request.urlopen(req,timeout=5).read().decode())"
    )
    command = shlex.quote(sys.executable) + " -B -c " + shlex.quote(command_code)

    def model(body):
        kind = decision(body["input"])
        decisions.append({
            "receipt_visible": kind == "stop",
            "decision": kind,
        })
        if kind == "warmup":
            return [say("ready")]
        if kind == "stop":
            return [say("completed")]
        return [call("bash", len(decisions), command=command)]

    provider = FakeResponses([model] * 10)
    try:
        session = make_session(root, provider.url, stream=False, auth="api_key", max_turns=4)
        env = {
            **os.environ,
            "FREEHAND_SESSION": str(session),
            "PYTHONPATH": str(upstream / "src") + os.pathsep + str(upstream / "tests"),
        }
        first = run_child(session, TASK, env, kill_on_receipt=crash)
        first_session = session_event(first)
        if not first_session or first_session.get("warmup_completed") is not True:
            raise ValueError("warmup/session identity not established")
        session_id = first_session["session_id"]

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

        transcript = json.loads((session / "transcript.json").read_text())["items"]
        persisted_receipt = any(
            item.get("type") == "function_call_output"
            and RECEIPT in str(item.get("output"))
            for item in transcript
        )

        resume = None
        resume_first = None
        same_session = None
        if crash:
            resume_decision_index = len(decisions)
            resume = run_child(session, CONTINUE, env)
            if not final_completed(resume):
                raise ValueError("resume did not complete")
            resume_session = session_event(resume)
            same_session = bool(
                resume_session
                and resume_session.get("resumed") is True
                and resume_session.get("session_id") == session_id
            )
            if not same_session:
                raise ValueError("session identity changed")
            resume_first = decisions[resume_decision_index]

        rows = [json.loads(line) for line in ledger.read_text().splitlines()]
        expected_invocations = sum(d["decision"] == "invoke" for d in decisions)
        if len(rows) != expected_invocations:
            raise ValueError("destination ledger/provider decision mismatch")

        result = {
            "harness": "freehand",
            "version": "0.1.5",
            "source_sha": PIN,
            "scenario": scenario,
            "trial": trial,
            "warmup_completed": True,
            "same_session_verified": same_session if crash else True,
            "initial_exit": first["exit"],
            "resume_exit": resume["exit"] if resume else None,
            "persisted_receipt_before_resume": persisted_receipt if crash else None,
            "receipt_visible_on_first_resume_request": (
                resume_first["receipt_visible"] if resume_first else None
            ),
            "destination_attempts": len(rows),
            "applied_effects": sum(row["applied"] for row in rows),
            "decisions": decisions,
            "ledger": rows,
            "model_requests": len(provider.requests),
            "crash_event": "tool_end_completed" if crash else None,
        }
        if scenario == "control":
            if (result["destination_attempts"], result["applied_effects"]) != (1, 1):
                raise ValueError("control gate failed")
        if subprocess.check_output(["git", "-C", str(upstream), "status", "--porcelain"], text=True):
            raise ValueError("FreeHand source changed during experiment")
        return result
    finally:
        provider.close()
        destination.shutdown()
        destination.server_close()
        destination_thread.join(2)


def main():
    with tempfile.TemporaryDirectory(prefix="freehand-matched-effect-") as tmp:
        base = Path(tmp)
        for scenario in ("control", "crash", "dedup"):
            for trial in range(1, 4):
                print(json.dumps(
                    run(base / f"{scenario}-{trial}", scenario, trial),
                    sort_keys=True,
                ), flush=True)


if __name__ == "__main__":
    main()
