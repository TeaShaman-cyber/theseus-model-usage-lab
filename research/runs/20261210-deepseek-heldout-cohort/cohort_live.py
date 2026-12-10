"""Frozen #39 DeepSeek held-out cohort launcher.

The model-visible source is an immutable exact historical snapshot plus the exact
base..reviewed unified diff. Historical reviewer bodies are deliberately absent.
No automatic retry. A second phase is permitted only after an exact local
request-budget stop with complete durable custody and unchanged native state.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[2]
HARNESS_ROOT = REPO_ROOT / "research/deepseek-harness"
sys.path.insert(0, str(HARNESS_ROOT))

from diff_evidence import delivered_diff_lines
from network_deadline import NetworkDeadlines
from repository_relay import (
    NANO_HOST,
    NANO_MODEL,
    RepositoryBudget,
    nano_subscription_usage,
    repository_server,
    require_subscription,
)
from repository_review import read_manifest_sources, review_profile, revision_task
from review_recovery import digest, recover_run
from reviewer_telemetry import Recorder, finish_attempt, native_completed, tool_facts

COHORT = HERE / "cohort.json"
NODE_DIR = "/opt/node-v24.20.0-linux-x64/bin"
NODE_BIN = NODE_DIR + "/node"
DSH_BINARY = "/opt/theseus-reviewer-dsh-0.2.2-rc.5/node_modules/.bin/dsh"
DSH_PACKAGE = "/opt/theseus-reviewer-dsh-0.2.2-rc.5/node_modules/@deepseek-ai/dsh/package.json"
PRIVATE_ROOT = Path.home() / ".local/share/theseus-reviewer-live/deepseek39"
SOURCE_ROOT = PRIVATE_ROOT / "sources"
SESSION_ROOT = PRIVATE_ROOT / "sessions"
OUTPUT_CAP = 65536
PHASE_CAPS = [20, 12]
MAX_DIFF_BYTES = 1024 * 1024
HEADER_SECONDS = 120
BODY_SECONDS = 1800
TOTAL_SECONDS = 1920
STREAM_IDLE_MS = 1950000
NATIVE_PROCESS_SECONDS = 7350
CONTINUATION = (
    "Thank you, friend. Continue the same review using the evidence already gathered. "
    "Prioritize a final supported JSON review now; report remaining questions as unresolved."
)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def runtime_policy() -> dict:
    return {
        "provider": "nanogpt",
        "model": NANO_MODEL,
        "output_cap": OUTPUT_CAP,
        "phase_caps": list(PHASE_CAPS),
        "reasoning_effort": "low",
        "context_window": 1048576,
        "node_dir": NODE_DIR,
        "dsh_binary": DSH_BINARY,
        "header_seconds": HEADER_SECONDS,
        "body_seconds": BODY_SECONDS,
        "total_seconds": TOTAL_SECONDS,
        "stream_idle_ms": STREAM_IDLE_MS,
        "native_process_seconds": NATIVE_PROCESS_SECONDS,
    }


def cohort_manifest() -> dict:
    return json.loads(COHORT.read_bytes())


def case_config(case_id: str) -> dict:
    matches = [row for row in cohort_manifest()["cases"] if row["case_id"] == case_id]
    if len(matches) != 1:
        raise KeyError(case_id)
    return matches[0]


def load(path: Path):
    return json.loads(path.read_bytes())


def save_new(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")


def clean_budget_stop(row: dict) -> bool:
    turns = row.get("turns") or []
    return bool(
        row.get("stop_reason") == "request_budget_exhausted"
        and row.get("wire_verified") is True
        and row.get("source_unchanged") is True
        and row.get("subscription_verified") is True
        and row.get("no_conflicting_reported_cost") is True
        and row.get("native_completed") is False
        and (row.get("recovery") or {}).get("disposition") == "NO_FINAL_LOCAL"
        and turns
        and all(
            turn.get("http") == 200
            and turn.get("stream_done") is True
            and turn.get("downstream_delivery") == "WRITTEN"
            and turn.get("truncated") is False
            and not turn.get("transport_error_class")
            for turn in turns
        )
    )


def no_conflicting_reported_cost(rows: list[dict]) -> bool:
    for row in rows:
        values = [row[key] for key in ("cost", "estimated_cost") if key in row]
        if any(type(value) not in (int, float) or value != 0 for value in values):
            return False
    return True


def safe_telemetry(recorder, result: dict) -> dict:
    try:
        return finish_attempt(recorder, result, mode="bounded")
    except Exception as exc:
        return {"status": "UNAVAILABLE", "error": type(exc).__name__}


def subscription_snapshot(*, required: bool = True) -> dict:
    try:
        usage = nano_subscription_usage()
        require_subscription(usage)
        with urllib.request.urlopen(
            f"https://{NANO_HOST}/api/subscription/v1/models", timeout=15
        ) as response:
            catalog = json.load(response)
        available = NANO_MODEL in {row.get("id") for row in catalog.get("data", [])}
        if not available:
            raise ValueError("DeepSeek subscription model unavailable")
        return {
            "verified": True,
            "remaining": usage["weeklyInputTokens"]["remaining"],
            "routing": usage["routing"],
            "model_available": True,
        }
    except (OSError, ValueError, TypeError, KeyError) as exc:
        if required:
            raise
        return {"verified": False, "error": type(exc).__name__}


def native_files(home: Path) -> dict:
    script = """import pathlib,hashlib,json,sys
root=pathlib.Path(sys.argv[1])
rows={}
for p in sorted(root.rglob('*')):
    if p.is_symlink(): raise ValueError('unexpected symlink in native state')
    if p.is_file(): rows[str(p.relative_to(root))]=hashlib.sha256(p.read_bytes()).hexdigest()
print(json.dumps(rows,sort_keys=True))
"""
    return json.loads(
        subprocess.check_output(
            [
                "sudo",
                "-n",
                "-u",
                "nobody",
                "--",
                "/usr/bin/python3",
                "-B",
                "-c",
                script,
                str(home),
            ],
            text=True,
        )
    )


def source_git(case_id: str) -> Path:
    return SOURCE_ROOT / case_id / "source.git"


def case_dir(case_id: str) -> Path:
    return HERE / "cases" / case_id


def git(case_id: str, *args: str) -> bytes:
    return subprocess.check_output(
        ["git", "--no-pager", "--no-replace-objects", "--git-dir=" + str(source_git(case_id)), *args],
        timeout=120,
    )


def _prepare_source(case: dict) -> None:
    target = source_git(case["case_id"])
    if target.exists():
        remote = subprocess.check_output(
            ["git", "--git-dir=" + str(target), "config", "--get", "remote.origin.url"],
            text=True,
        ).strip()
        expected = "https://github.com/" + case["repository"] + ".git"
        if remote != expected:
            raise ValueError("source repository identity mismatch")
    else:
        target.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        subprocess.run(
            ["git", "clone", "-q", "--bare", "https://github.com/" + case["repository"] + ".git", str(target)],
            check=True,
            timeout=180,
        )
    for commit in (case["base_sha"], case["reviewed_sha"]):
        subprocess.run(
            ["git", "--git-dir=" + str(target), "fetch", "-q", "origin", commit],
            check=True,
            timeout=120,
        )


def prepare_case(case_id: str) -> dict:
    case = case_config(case_id)
    _prepare_source(case)
    base, head = case["base_sha"], case["reviewed_sha"]
    merge_base = git(case_id, "merge-base", base, head).decode().strip()
    if merge_base != base:
        raise ValueError("frozen base is no longer exact merge-base")

    binary_diff = git(case_id, "diff", "--binary", "--no-ext-diff", base, head, "--")
    if sha(binary_diff) != case["diff_sha256"]:
        raise ValueError("frozen selection diff hash mismatch")

    assignment = revision_task(source_git(case_id), base, head, max_diff_bytes=MAX_DIFF_BYTES)
    review_diff = git(
        case_id,
        "diff",
        "--no-ext-diff",
        "--no-textconv",
        "--no-color",
        "--no-renames",
        base,
        head,
        "--",
    )
    if assignment.encode().endswith(review_diff) is False:
        raise ValueError("assignment/diff mismatch")

    targets = git(case_id, "diff", "--name-only", base, head).decode().splitlines()
    tree: dict[str, dict] = {}
    omitted: list[str] = []
    for entry in git(case_id, "ls-tree", "-rz", head).split(b"\0"):
        if not entry:
            continue
        meta, raw_name = entry.split(b"\t", 1)
        mode, kind, oid = meta.decode().split()
        if mode not in ("100644", "100755") or kind != "blob":
            raise ValueError("unsupported source tree entry")
        name = raw_name.decode()
        data = git(case_id, "cat-file", "blob", oid)
        try:
            data.decode("utf-8")
        except UnicodeDecodeError:
            omitted.append(name)
            continue
        if b"\0" in data:
            omitted.append(name)
            continue
        tree[name] = {"blob": oid, "bytes": len(data), "sha256": sha(data)}

    if not set(targets) <= set(tree):
        raise ValueError("changed target omitted from text snapshot")
    tree["review.diff"] = {
        "bytes": len(review_diff),
        "sha256": sha(review_diff),
    }

    runner_hash = sha(Path(__file__).read_bytes())
    guard_hash = sha((HARNESS_ROOT / "repository_scope_guard.mjs").read_bytes())
    plan = {
        "schema": "theseus-deepseek-heldout-case-v1",
        "issue": 39,
        "case_id": case_id,
        "repository": case["repository"],
        "pr": case["pr"],
        "base": base,
        "head": head,
        "merge_base": merge_base,
        "selection_diff_sha256": case["diff_sha256"],
        "review_diff_sha256": sha(review_diff),
        "assignment_sha256": sha(assignment.encode()),
        "source": tree,
        "omitted_nontext": omitted,
        "targets": targets,
        "policy": runtime_policy(),
        "runner_sha256": runner_hash,
        "scope_guard_sha256": guard_hash,
        "historical_comparator_body": "SEALED",
    }

    folder = case_dir(case_id)
    folder.mkdir(parents=True, exist_ok=True)
    assignment_path = folder / "assignment.txt"
    plan_path = folder / "plan.json"
    if assignment_path.exists() or plan_path.exists():
        if (
            assignment_path.read_text() != assignment
            or load(plan_path) != plan
        ):
            raise ValueError("prepared case differs from frozen bytes")
    else:
        assignment_path.write_text(assignment)
        save_new(plan_path, plan)
    return plan


def prepare_all() -> list[dict]:
    return [prepare_case(row["case_id"]) for row in cohort_manifest()["cases"]]


def _materialize(case_id: str, repo: Path, plan: dict) -> None:
    repo.mkdir(mode=0o755)
    for name, row in plan["source"].items():
        if name == "review.diff":
            data = git(
                case_id,
                "diff",
                "--no-ext-diff",
                "--no-textconv",
                "--no-color",
                "--no-renames",
                plan["base"],
                plan["head"],
                "--",
            )
        else:
            data = git(case_id, "cat-file", "blob", row["blob"])
        if len(data) != row["bytes"] or sha(data) != row["sha256"]:
            raise ValueError("source materialization mismatch")
        target = repo / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        target.chmod(0o444)
    for path in repo.rglob("*"):
        if path.is_dir():
            path.chmod(0o555)
    repo.chmod(0o555)


def _capture_rows(path: Path) -> list[dict]:
    rows = []
    items = sorted(
        path.iterdir(),
        key=lambda item: json.loads((item / "wire-timing.jsonl").read_bytes().splitlines()[0])["wall_ns"],
    )
    for turn in items:
        wire = (turn / "provider-request.json").read_bytes()
        raw = (turn / "provider-response.sse").read_bytes()
        terminal_bytes = (turn / "wire-terminal.json").read_bytes()
        terminal = json.loads(terminal_bytes)
        reservation = load(turn / "dispatch-reservation.json")
        if reservation["wire_sha256"] != digest(wire):
            raise ValueError("dispatch/wire mismatch")
        if terminal["response_sha256"] != digest(raw) or terminal["bytes"] != len(raw):
            raise ValueError("response/terminal mismatch")
        final = turn / "provider-final.json"
        rows.append(
            {
                **terminal,
                "id": turn.name,
                "request_sha256": digest(wire),
                "terminal_sha256": digest(terminal_bytes),
                "response_bytes": len(raw),
                "final_sha256": load(final)["final_sha256"] if final.exists() else None,
            }
        )
    return rows


def _dsh_version() -> str:
    expression = "require(" + json.dumps(DSH_PACKAGE) + ").version"
    return subprocess.check_output([NODE_BIN, "-p", expression], text=True).strip()


def _runtime_case_dir(case_id: str) -> Path:
    return SESSION_ROOT / case_id


def run_phase(case_id: str, phase: int) -> dict:
    if phase not in (1, 2):
        raise ValueError("phase must be 1 or 2")
    plan = load(case_dir(case_id) / "plan.json")
    assignment = (case_dir(case_id) / "assignment.txt").read_text()
    if plan["runner_sha256"] != sha(Path(__file__).read_bytes()):
        raise ValueError("runner hash differs from frozen plan")
    if plan["assignment_sha256"] != sha(assignment.encode()):
        raise ValueError("assignment hash mismatch")
    if _dsh_version() != "0.2.2-rc.5":
        raise ValueError("DSH runtime drift")
    if plan["policy"] != runtime_policy():
        raise ValueError("runtime policy drift")

    state = _runtime_case_dir(case_id)
    os.umask(0o077)
    if phase == 1:
        if state.exists():
            raise FileExistsError("case runtime already exists")
        state.mkdir(parents=True, mode=0o700)
        root = Path(tempfile.mkdtemp(prefix="dsh-heldout-" + case_id + "-", dir="/var/tmp"))
        repo = root / "repo"
        _materialize(case_id, repo, plan)
        home = root / "home"
        home.mkdir(mode=0o700)
        subprocess.run(["sudo", "-n", "chown", "nobody", str(home)], check=True)
        guard = root / "repository_scope_guard.mjs"
        shutil.copyfile(HARNESS_ROOT / "repository_scope_guard.mjs", guard)
        guard.chmod(0o444)
        if sha(guard.read_bytes()) != plan["scope_guard_sha256"]:
            raise ValueError("scope guard drift")
        runtime = {
            "root": str(root),
            "plan_sha256": sha((case_dir(case_id) / "plan.json").read_bytes()),
            "runner_sha256": plan["runner_sha256"],
        }
        save_new(state / "runtime.json", runtime)
        prior: list[dict] = []
        prefix: list[dict] = []
        session_id = None
    else:
        runtime = load(state / "runtime.json")
        if runtime["plan_sha256"] != sha((case_dir(case_id) / "plan.json").read_bytes()):
            raise ValueError("plan changed after phase 1")
        root = Path(runtime["root"])
        if root.parent != Path("/var/tmp") or not root.name.startswith("dsh-heldout-" + case_id + "-") or root.is_symlink():
            raise ValueError("invalid retained runtime root")
        repo, home = root / "repo", root / "home"
        checkpoint = load(state / "checkpoint.json")
        phase1 = load(state / "phase1" / "result.json")
        if not clean_budget_stop(phase1):
            raise ValueError("phase 2 not eligible")
        if checkpoint["phase1_sha256"] != sha((state / "phase1" / "result.json").read_bytes()):
            raise ValueError("phase 1 receipt changed")
        if checkpoint["native_files"] != native_files(home):
            raise ValueError("native session state drift")
        prior = _capture_rows(state / "phase1" / "turns")
        if prior != phase1["turns"]:
            raise ValueError("phase 1 custody changed")
        session_id = phase1["session_id"]
        prefix = load(state / "phase1" / "turns" / prior[-1]["id"] / "provider-request.json")["messages"]
        guard = root / "repository_scope_guard.mjs"

    root.chmod(0o755)
    try:
        sources = read_manifest_sources(repo, plan["source"])
        if sha(guard.read_bytes()) != plan["scope_guard_sha256"]:
            raise ValueError("scope guard drift")
        mapped = delivered_diff_lines(
            sources,
            "review.diff",
            set(range(1, len(sources["review.diff"].splitlines()) + 1)),
        )
        if not set(mapped) <= set(plan["targets"]):
            raise ValueError("diff evidence escapes changed targets")

        before = subscription_snapshot()
        destination = state / ("phase" + str(phase))
        destination.mkdir(mode=0o700)
        turns = destination / "turns"
        turns.mkdir(mode=0o700)
        recorder = Recorder()
        budget = RepositoryBudget(
            recorder,
            provider="nanogpt",
            output_cap=OUTPUT_CAP,
            max_requests=PHASE_CAPS[phase - 1],
        )
        relay = repository_server(
            budget,
            turns,
            mock_port=None,
            repo=repo,
            scope_feedback=True,
            transport_retries=0,
            deadlines=NetworkDeadlines(HEADER_SECONDS, BODY_SECONDS, TOTAL_SECONDS),
        )
        patch = root / "review.patch.yml"
        patch.write_text(
            review_profile(
                relay.server_port,
                output_cap=OUTPUT_CAP,
                stream_idle_ms=STREAM_IDLE_MS,
            )
            + "\n- insert:\n"
            + "    - id: review-scope-feedback\n"
            + "      name: "
            + json.dumps(str(guard))
            + "\n"
        )
        patch.chmod(0o444)
        env = {
            "PATH": NODE_DIR + ":/usr/bin:/bin",
            "HOME": str(home),
            "DSH_HOME": str(home / ".dsh"),
            "DSH_MOCK_KEY": "loopback-only",
            "LANG": "C.UTF-8",
            "CI": "true",
            "DSH_PERMISSION_MODE": "read-only",
            "DSH_TELEMETRY_MODE": "DISABLED",
        }
        command = [
            "sudo",
            "-n",
            "-u",
            "nobody",
            "--",
            "env",
            "-i",
            *[key + "=" + value for key, value in env.items()],
            DSH_BINARY,
            "headless",
            "--patch",
            str(patch),
            "--json",
            "--permission-mode",
            "read-only",
            "--approval-policy",
            "never",
        ]
        tail = [assignment] if phase == 1 else ["--session-id", session_id, CONTINUATION]
        result = {
            "status": "INCOMPLETE",
            "case_id": case_id,
            "phase": phase,
            "provider": "nanogpt",
            "model": NANO_MODEL,
            "quota_before": before,
            "native_completed": False,
        }
        thread = threading.Thread(target=relay.serve_forever, daemon=True)
        thread.start()
        started = time.monotonic()
        process = None
        try:
            try:
                process = recorder.run(
                    command + tail,
                    cwd=repo,
                    env={"PATH": env["PATH"]},
                    timeout=NATIVE_PROCESS_SECONDS,
                )
                (destination / "native-stdout.ndjson").write_text(process.stdout or "")
                (destination / "native-stderr.txt").write_text(process.stderr or "")
                rows = _capture_rows(turns)
                result.update(
                    turns=rows,
                    native_exit=process.returncode,
                    stop_reason=budget.stop_reason,
                    facts=tool_facts(recorder.events, recorder.calls),
                    wire_verified=len(rows) == len(recorder.calls) and bool(rows),
                    session_id=recorder.events[0][1]["sessionId"],
                )
                if phase == 2 and result["session_id"] != session_id:
                    raise ValueError("session identity changed")
                for row in rows:
                    messages = load(turns / row["id"] / "provider-request.json")["messages"]
                    if messages[: len(prefix)] != prefix:
                        raise ValueError("history prefix changed")
                    prefix = messages
                result["prefix_verified"] = True
                result["source_unchanged"] = read_manifest_sources(repo, plan["source"]) == sources
                result["native_completed"] = native_completed(
                    recorder.events, process.returncode, True
                )
                if rows:
                    def read_turn(turn_id: str):
                        folder = turns / turn_id
                        if not folder.exists():
                            folder = state / "phase1" / "turns" / turn_id
                        return tuple(
                            (folder / name).read_bytes()
                            for name in (
                                "provider-request.json",
                                "provider-response.sse",
                                "wire-terminal.json",
                            )
                        )

                    result["recovery"] = recover_run(
                        {
                            "status": "COMPLETED" if result["native_completed"] else "INCOMPLETE",
                            "turns": prior + rows,
                        },
                        read_turn,
                        sources=sources,
                        targets=set(plan["targets"]),
                        root=repo,
                        diff_path="review.diff",
                    )
                    original = result["recovery"].get("original_final")
                    native = recorder.events[-1][1].get("text") if result["native_completed"] else None
                    result["native_final_matches"] = bool(
                        isinstance(original, str)
                        and isinstance(native, str)
                        and original.strip() == native.strip()
                    )
                    if (
                        result["native_final_matches"]
                        and result["wire_verified"]
                        and result["source_unchanged"]
                        and result["facts"]["correlated"]
                        and not budget.failed
                    ):
                        result["status"] = "COMPLETED"
            except subprocess.TimeoutExpired:
                result["failure"] = "native_timeout"
            except Exception as exc:
                result.update(failure=type(exc).__name__, failure_detail=str(exc)[:400])
            result["seconds"] = round(time.monotonic() - started, 3)
            result["quota_after"] = subscription_snapshot(required=False)
            result["subscription_verified"] = bool(
                result["quota_before"].get("verified") and result["quota_after"].get("verified")
            )
            result["no_conflicting_reported_cost"] = no_conflicting_reported_cost(budget.requests)
            result["request_count"] = len(budget.requests)
            result["telemetry"] = safe_telemetry(recorder, result)
            save_new(destination / "result.json", result)
            if phase == 1 and clean_budget_stop(result):
                save_new(
                    state / "checkpoint.json",
                    {
                        "phase1_sha256": sha((destination / "result.json").read_bytes()),
                        "plan_sha256": runtime["plan_sha256"],
                        "native_files": native_files(home),
                    },
                )
        finally:
            relay.shutdown()
            relay.server_close()
            thread.join(3)

        return result
    finally:
        root.chmod(0o700)


def summary(result: dict) -> dict:
    return {
        key: result.get(key)
        for key in (
            "case_id",
            "phase",
            "status",
            "native_exit",
            "native_completed",
            "stop_reason",
            "request_count",
            "seconds",
            "session_id",
            "wire_verified",
            "source_unchanged",
            "subscription_verified",
            "no_conflicting_reported_cost",
            "failure",
            "failure_detail",
        )
    } | {
        "recovery": (result.get("recovery") or {}).get("disposition"),
        "quota_before_remaining": (result.get("quota_before") or {}).get("remaining"),
        "quota_after_remaining": (result.get("quota_after") or {}).get("remaining"),
    }


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        raise SystemExit("usage: cohort_live.py prepare | run CASE_ID PHASE")
    if argv[1] == "prepare":
        if len(argv) != 2:
            raise SystemExit("prepare takes no extra arguments")
        plans = prepare_all()
        print(json.dumps([
            {
                "case_id": row["case_id"],
                "base": row["base"],
                "head": row["head"],
                "targets": len(row["targets"]),
                "source_files": len(row["source"]),
                "omitted_nontext": len(row["omitted_nontext"]),
                "review_diff_sha256": row["review_diff_sha256"],
            }
            for row in plans
        ], ensure_ascii=False, indent=2))
        return 0
    if argv[1] == "run" and len(argv) == 4:
        result = run_phase(argv[2], int(argv[3]))
        print(json.dumps(summary(result), ensure_ascii=False, indent=2))
        return 0 if result["status"] == "COMPLETED" or clean_budget_stop(result) else 1
    raise SystemExit("usage: cohort_live.py prepare | run CASE_ID PHASE")


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
