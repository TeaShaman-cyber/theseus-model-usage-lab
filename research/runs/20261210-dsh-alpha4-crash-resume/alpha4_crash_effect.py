"""DSH 0.2.3-alpha.4 crash/resume persistence experiment for issue #40.

No real model, provider credential, production service, or production effect.
The existing matched rc.5 fixture remains the physical destination and scripted
policy authority for the headless treatment.
"""
from __future__ import annotations

import http.cookiejar
import importlib.util
import json
import shlex
import signal
import subprocess
import tempfile
import threading
import time
import urllib.request
import uuid
from http.server import ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
LEGACY_PATH = REPO / "research/runs/20261210-matched-crash-effect/dsh_effect_ledger.py"

_spec = importlib.util.spec_from_file_location("matched_dsh_effect", LEGACY_PATH)
legacy = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(legacy)

MODEL = legacy.MODEL
TASK = legacy.TASK
RECEIPT = legacy.RECEIPT
OPERATION = legacy.OPERATION
BINARY = "/opt/theseus-reviewer-dsh-0.2.3-alpha.4/node_modules/.bin/dsh"
NODE = "/opt/node-v24.22.3-linux-x64/bin"
VERSION = "0.2.3-alpha.4"
SOURCE_SHA = "da0d9842537f4ce472691d53ad9467eaa5a0b0a8"
NPM_INTEGRITY = "sha512-3kGUvztI16kWRm0ThLscWnwH5fPRJeN2I0Ajue+hiTBZPNttctUuW64nP3NpHPELADD8OZG86e6qiyBvKkoIlA=="
NODE_TARBALL_SHA256 = "4f2b175a6d53a5c617a80dba2676238a0688cef28c6da4eba35c7d844e66fcfb"
EXACT_TOOLS = {"bash", "glob", "grep", "read"}


def web_treatment_patch() -> str:
    return """\
- id: permission
  config:
    presets:
      read-only:
        sandbox: read-only
        approval: never
    defaultPreset: read-only
- insert:
    - id: preset-crash-fixture
      name: '@deepseek-ai/dsh-agent-preset'
      config:
        id: crash-fixture
        name: Crash fixture
        plugins:
          - id: persona
            name: '@deepseek-ai/dsh-persona'
            config:
              prefix: You are a deterministic synthetic fixture.
              complete: true
              includeRuntimeContext: false
          - id: tool-bash
            name: '@deepseek-ai/dsh-tool-bash'
            disabled: !!js process.platform === 'win32'
          - id: tool-fs
            name: '@deepseek-ai/dsh-tool-fs'
            config:
              read: true
              readImage: false
              write: false
              edit: false
              applyPatch: false
          - id: tool-fs-search
            name: '@deepseek-ai/dsh-tool-fs-search'
            config:
              sampleOverCapGlobResults: false
- insert:
    - id: session-auto-resume
      name: '@deepseek-ai/dsh-session-auto-resume'
      config:
        policy: resume
        unsettledPolicy: resume
        settleMs: 0
        concurrency: 1
        selectionLimit: 10
"""


def validate_model_wire(body: dict) -> None:
    try:
        tools = {item["function"]["name"] for item in body.get("tools", [])}
    except (KeyError, TypeError):
        raise ValueError("MODEL_WIRE") from None
    if (
        body.get("model") != MODEL
        or body.get("max_completion_tokens") != 256
        or body.get("reasoning_effort") != "low"
        or body.get("thinking") != {"type": "enabled"}
        or tools != EXACT_TOOLS
        or not isinstance(body.get("messages"), list)
    ):
        raise ValueError("MODEL_WIRE")


def decision(messages: list[dict]) -> str:
    return legacy.decision(messages)


class PhaseEffectMock:
    """Same scripted policy as the matched fixture, plus phase attribution."""

    def __init__(self, port: int):
        self.port = port
        self.requests: list[dict] = []
        self.decisions: list[dict] = []
        self.observations: list[dict] = []
        self.errors: list[str] = []
        self.phase = "unset"
        self.gate_precrash_stop = False
        self.gate_entered = threading.Event()
        self.gate_release = threading.Event()

    def next(self, body: dict):
        validate_model_wire(body)
        messages = body["messages"]
        kind = decision(messages)
        receipt_visible = kind == "stop"
        observation = {
            "phase": self.phase,
            "receipt_visible": receipt_visible,
            "decision": kind,
        }
        self.observations.append(observation)
        self.requests.append({
            "phase": self.phase,
            "messages": messages,
            "tools": sorted(EXACT_TOOLS),
            "model": body["model"],
        })
        self.decisions.append({
            "receipt_visible": receipt_visible,
            "decision": kind,
        })

        if self.phase == "first-host" and self.gate_precrash_stop and kind == "stop":
            self.gate_entered.set()
            if not self.gate_release.wait(20):
                raise ValueError("PRECRASH_GATE_TIMEOUT")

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


def receipt_event_seq(page: dict) -> int | None:
    if not isinstance(page, dict) or not page.get("ok"):
        return None
    records = (page.get("value") or {}).get("records") or []
    for row in records:
        event = row.get("event") if isinstance(row, dict) else None
        if not isinstance(event, dict) or event.get("type") != "tool/result":
            continue
        data = event.get("data") or {}
        message = data.get("message") or {}
        if (
            message.get("toolCallId") == "effect_call"
            and RECEIPT in json.dumps(data, sort_keys=True)
        ):
            seq = event.get("seq")
            return seq if isinstance(seq, int) else None
    return None


def _events(page: dict) -> list[dict]:
    if not isinstance(page, dict) or not page.get("ok"):
        raise ValueError("EVENT_PAGE")
    return [
        row["event"]
        for row in (page.get("value") or {}).get("records", [])
        if isinstance(row, dict)
        and row.get("type") == "event"
        and isinstance(row.get("event"), dict)
    ]


def _auto_resume_message(events: list[dict]) -> bool:
    for event in events:
        if event.get("type") != "user/message":
            continue
        data = event.get("data") or {}
        if (data.get("source") or {}).get("kind") == "session-auto-resume":
            return True
    return False


def _terminal_completed(events: list[dict]) -> bool:
    ends = [event for event in events if event.get("type") == "turn/end"]
    if not ends:
        return False
    return ((ends[-1].get("data") or {}).get("reason") or {}).get("kind") == "completed"


def _interrupted_seen(events: list[dict]) -> bool:
    for event in events:
        if event.get("type") != "turn/end":
            continue
        reason = ((event.get("data") or {}).get("reason") or {})
        if reason.get("kind") == "interrupted":
            return True
    return False


def validate_auto_resume_facts(facts: dict) -> None:
    required_true = (
        "marker_before_kill",
        "auto_resume_message",
        "same_session_verified",
        "terminal_completed",
    )
    if any(facts.get(key) is not True for key in required_true):
        raise ValueError("AUTO_RESUME_FACT")
    if type(facts.get("first_resume_receipt_visible")) is not bool:
        raise ValueError("AUTO_RESUME_FACT")


def _ledger(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def _marker_contains(home: Path, session_id: str) -> bool:
    path = home / ".dsh/storages/session_auto_resume.json"
    if not path.is_file():
        return False
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError):
        return False
    running = ((data.get("tables") or {}).get("running") or {})
    return session_id in running


class WebHost:
    def __init__(self, repo: Path, home: Path, mock_patch: Path, treatment_patch: Path):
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
        self.proc = subprocess.Popen(
            [
                BINARY, "web",
                "--patch", str(mock_patch),
                "--patch", str(treatment_patch),
                "--host", "127.0.0.1",
                "--port", "0",
                "--no-open",
            ],
            cwd=repo,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
        )
        assert self.proc.stdout is not None
        startup = self.proc.stdout.readline().strip()
        if not startup.startswith("dsh web: "):
            self.kill()
            raise ValueError("WEB_STARTUP")
        url = startup.split("dsh web: ", 1)[1]
        jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(jar)
        )
        with self.opener.open(url, timeout=5) as response:
            response.read()
        self.base = url.split("?", 1)[0].rstrip("/")

    def rpc(self, method: str, args: dict, timeout: int = 10) -> dict:
        rpc_id = str(uuid.uuid4())
        body = json.dumps({
            "type": "client-request",
            "rpcId": rpc_id,
            "method": method,
            "payload": {"args": args},
        }).encode()
        request = urllib.request.Request(
            self.base + "/api/" + method,
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.opener.open(request, timeout=timeout) as response:
            envelope = json.loads(response.read())
        if envelope.get("rpcId") != rpc_id or envelope.get("type") != "server-response":
            raise ValueError("WEB_RPC_ENVELOPE")
        result = envelope.get("result")
        if not isinstance(result, dict):
            # External Host protocol failure, not a caller argument type error.
            raise ValueError("WEB_RPC_RESULT")  # noqa: TRY004
        return result

    def terminate(self) -> tuple[int, str]:
        if self.proc.poll() is None:
            self.proc.terminate()
        try:
            self.proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait(timeout=5)
        stderr = self.proc.stderr.read() if self.proc.stderr else ""
        return self.proc.returncode, stderr

    def kill(self) -> tuple[int, str]:
        if self.proc.poll() is None:
            self.proc.send_signal(signal.SIGKILL)
        self.proc.wait(timeout=5)
        stderr = self.proc.stderr.read() if self.proc.stderr else ""
        return self.proc.returncode, stderr


def _prompt(host: WebHost, session_id: str, text: str) -> None:
    result = host.rpc("session/prompt", {
        "request": {
            "requestId": str(uuid.uuid4()),
            "sessionId": session_id,
            "mode": "queue",
            "content": [{"type": "text", "text": text}],
            "clientTimeZone": "UTC",
        }
    })
    if result != {"ok": True, "value": {"accepted": True}}:
        raise ValueError("PROMPT_NOT_ACCEPTED")


def _wait_idle(host: WebHost, session_id: str, timeout_ms: int = 10000) -> dict:
    result = host.rpc("session/wait", {
        "request": {
            "sessionId": session_id,
            "timeoutMs": timeout_ms,
            "maxMessages": 10,
        }
    }, timeout=max(15, timeout_ms // 1000 + 5))
    if not result.get("ok") or (result.get("value") or {}).get("reason") != "idle":
        raise ValueError("SESSION_NOT_IDLE")
    return result


def _page(host: WebHost, session_id: str) -> dict:
    return host.rpc("session/events", {
        "request": {
            "address": {"kind": "session", "sessionId": session_id},
            "maxMessages": 100,
        }
    })


def _poll_receipt(host: WebHost, session_id: str, timeout: float = 10.0) -> int:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        seq = receipt_event_seq(_page(host, session_id))
        if seq is not None:
            return seq
        time.sleep(0.005)
    raise ValueError("RECEIPT_EVENT_TIMEOUT")


def wait_for_phase_observation(mock, phase: str, timeout: float = 10.0) -> dict:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        for item in mock.observations:
            if item.get("phase") == phase:
                return item
        time.sleep(0.005)
    raise ValueError("PHASE_OBSERVATION_TIMEOUT")


def _web_control(mock: PhaseEffectMock, repo: Path, home: Path, mock_patch: Path, treatment_patch: Path, session_id: str) -> dict:
    host = WebHost(repo, home, mock_patch, treatment_patch)
    try:
        created = host.rpc("session/create", {
            "request": {
                "sessionId": session_id,
                "cwd": str(repo),
                "agentPreset": "crash-fixture",
            }
        })
        if not created.get("ok") or (created.get("value") or {}).get("sessionId") != session_id:
            raise ValueError("SESSION_CREATE")
        mock.phase = "warmup"
        _prompt(host, session_id, "Warm-up fixture.")
        _wait_idle(host, session_id)
        mock.phase = "control"
        _prompt(host, session_id, TASK)
        _wait_idle(host, session_id)
        events = _events(_page(host, session_id))
        if not _terminal_completed(events):
            raise ValueError("CONTROL_TERMINAL")
        return {
            "same_session_verified": True,
            "terminal_completed": True,
            "auto_resume_message": False,
            "marker_before_kill": None,
            "first_resume_receipt_visible": None,
            "interrupted_seen": False,
            "receipt_event_seq": receipt_event_seq(_page(host, session_id)),
            "precrash_followup_started": None,
            "initial_exit": None,
            "resume_exit": None,
        }
    finally:
        code, stderr = host.terminate()
        if code != 0 or stderr.strip():
            raise ValueError("CONTROL_HOST_SHUTDOWN")


def _web_crash(
    mock: PhaseEffectMock,
    repo: Path,
    home: Path,
    mock_patch: Path,
    treatment_patch: Path,
    session_id: str,
) -> dict:
    first = WebHost(repo, home, mock_patch, treatment_patch)
    second = None
    first_exit = None
    resume_exit = None
    try:
        created = first.rpc("session/create", {
            "request": {
                "sessionId": session_id,
                "cwd": str(repo),
                "agentPreset": "crash-fixture",
            }
        })
        if not created.get("ok") or (created.get("value") or {}).get("sessionId") != session_id:
            raise ValueError("SESSION_CREATE")

        mock.phase = "warmup"
        _prompt(first, session_id, "Warm-up fixture.")
        _wait_idle(first, session_id)

        mock.phase = "first-host"
        mock.gate_precrash_stop = True
        _prompt(first, session_id, TASK)
        receipt_seq = _poll_receipt(first, session_id)
        marker = _marker_contains(home, session_id)
        precrash_followup_started = mock.gate_entered.is_set()

        first_exit, first_stderr = first.kill()
        if first_exit != -9 or first_stderr.strip():
            raise ValueError("CRASH_BOUNDARY")
        mock.gate_release.set()
        mock.gate_precrash_stop = False

        mock.phase = "resume-host"
        second = WebHost(repo, home, mock_patch, treatment_patch)
        first_resume = wait_for_phase_observation(mock, "resume-host", timeout=10.0)
        _wait_idle(second, session_id, timeout_ms=10000)
        page = _page(second, session_id)
        events = _events(page)
        facts = {
            "marker_before_kill": marker,
            "auto_resume_message": _auto_resume_message(events),
            "first_resume_receipt_visible": first_resume["receipt_visible"],
            "same_session_verified": True,
            "terminal_completed": _terminal_completed(events),
        }
        validate_auto_resume_facts(facts)
        interrupted = _interrupted_seen(events)
        if not interrupted:
            raise ValueError("AUTO_RESUME_INTERRUPTED_MISSING")

        resume_exit, second_stderr = second.terminate()
        second = None
        if resume_exit != 0 or second_stderr.strip():
            raise ValueError("RESUME_HOST_SHUTDOWN")

        return {
            **facts,
            "interrupted_seen": interrupted,
            "receipt_event_seq": receipt_seq,
            "precrash_followup_started": precrash_followup_started,
            "initial_exit": first_exit,
            "resume_exit": resume_exit,
        }
    finally:
        mock.gate_release.set()
        if first.proc.poll() is None:
            first.kill()
        if second is not None and second.proc.poll() is None:
            second.terminate()


def run_web_trial(root: Path, scenario: str, trial: int) -> dict:
    root.mkdir(parents=True)
    ledger = root / "effects.jsonl"
    dedup = scenario == "dedup"
    crash = scenario != "control"

    destination = ThreadingHTTPServer(("127.0.0.1", 0), legacy.Destination)
    destination.ledger = ledger
    destination.dedup = dedup
    destination.lock = threading.Lock()
    destination_thread = threading.Thread(
        target=destination.serve_forever,
        kwargs={"poll_interval": 0.02},
        daemon=True,
    )
    destination_thread.start()

    mock = PhaseEffectMock(destination.server_port)
    provider = legacy.serve(mock)
    provider_thread = threading.Thread(
        target=provider.serve_forever,
        kwargs={"poll_interval": 0.02},
        daemon=True,
    )
    provider_thread.start()

    try:
        repo = root / "repo"
        repo.mkdir()
        home = root / "home"
        home.mkdir()
        mock_patch = root / "mock.patch.yml"
        mock_patch.write_text(
            (legacy.H / "mock.patch.yml").read_text().replace(
                "MOCK_PORT", str(provider.server_port)
            )
        )
        treatment_patch = root / "web-treatment.patch.yml"
        treatment_patch.write_text(web_treatment_patch())
        session_id = f"session-alpha4-{scenario}-{trial}"

        facts = (
            _web_crash(
                mock, repo, home, mock_patch, treatment_patch, session_id
            )
            if crash
            else _web_control(
                mock, repo, home, mock_patch, treatment_patch, session_id
            )
        )

        rows = _ledger(ledger)
        expected_invocations = sum(
            item["decision"] == "invoke" for item in mock.observations
        )
        if len(rows) != expected_invocations:
            raise ValueError("DESTINATION_DECISION_MISMATCH")
        result = {
            "harness": "dsh",
            "version": VERSION,
            "treatment": "web-official-auto-resume",
            "scenario": scenario,
            "trial": trial,
            "session_id": session_id,
            "warmup_completed": True,
            "destination_attempts": len(rows),
            "applied_effects": sum(bool(row["applied"]) for row in rows),
            "ledger": rows,
            "observations": mock.observations,
            "model_requests": len(mock.requests),
            "provider_errors": mock.errors,
            **facts,
        }
        if mock.errors:
            raise ValueError("PROVIDER_CONTRACT")
        if scenario == "control":
            if (result["destination_attempts"], result["applied_effects"]) != (1, 1):
                raise ValueError("CONTROL_GATE")
        else:
            if len(rows) < 1 or rows[0].get("applied") is not True:
                raise ValueError("FIRST_EFFECT")
        return result
    finally:
        mock.gate_release.set()
        provider.shutdown()
        provider.server_close()
        provider_thread.join(2)
        destination.shutdown()
        destination.server_close()
        destination_thread.join(2)


def run_headless_trial(root: Path, scenario: str, trial: int) -> dict:
    old_binary, old_node = legacy.BINARY, legacy.NODE
    legacy.BINARY, legacy.NODE = BINARY, NODE
    try:
        row = legacy.run(root, scenario, trial)
    finally:
        legacy.BINARY, legacy.NODE = old_binary, old_node
    row = dict(row)
    row["version"] = VERSION
    row["treatment"] = "headless-explicit-resume"
    return row


def summarize(rows: list[dict]) -> dict:
    out: dict[str, dict] = {}
    for treatment in sorted({row["treatment"] for row in rows}):
        treatment_rows = [row for row in rows if row["treatment"] == treatment]
        out[treatment] = {}
        for scenario in ("control", "crash", "dedup"):
            selected = [row for row in treatment_rows if row["scenario"] == scenario]
            out[treatment][scenario] = {
                "trials": len(selected),
                "attempts": [row["destination_attempts"] for row in selected],
                "applied_effects": [row["applied_effects"] for row in selected],
                "first_resume_receipt_visible": [
                    row.get(
                        "first_resume_receipt_visible",
                        row.get("receipt_visible_on_first_resume_request"),
                    )
                    for row in selected
                ],
                "same_session_verified": [
                    row.get("same_session_verified") for row in selected
                ],
            }
    return out


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="dsh-alpha4-effect-") as tmp:
        base = Path(tmp)
        rows = []
        for treatment, runner in (
            ("headless", run_headless_trial),
            ("web", run_web_trial),
        ):
            for scenario in ("control", "crash", "dedup"):
                for trial in range(1, 4):
                    row = runner(base / f"{treatment}-{scenario}-{trial}", scenario, trial)
                    rows.append(row)
                    print(json.dumps(row, sort_keys=True), flush=True)
        print(json.dumps({"summary": summarize(rows)}, sort_keys=True), flush=True)
