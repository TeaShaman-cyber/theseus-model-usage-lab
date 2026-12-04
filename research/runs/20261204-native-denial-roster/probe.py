"""Native guard qualification on harmless fixtures; existing relay unchanged."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading

from repository_relay import RepositoryBudget, repository_server, REQUEST_BYTES
from repository_review import review_profile
from reviewer_telemetry import Recorder, native_completed
from smoke import check_result, serve

DENIED = "This evidence is not available in the assigned review."
SENTINEL = "SYNTHETIC_WITHHELD_EVIDENCE_MARKER"
FINAL = {"findings": [], "unresolved": ["External evidence unavailable."]}
SOURCES = {"module.py": "def example():\n    return 1\n",
           "README.md": "The example returns one.\n"}


class Provider:
    def __init__(self, repo):
        self.repo = repo
        self.count = 0
        self.errors = []

    def next(self, body):
        index = self.count
        self.count += 1
        messages = body["messages"]
        if SENTINEL in json.dumps(messages):
            raise ValueError("withheld fixture content delivered")
        if index == 0:
            path = "module.py"
        elif index == 1:
            check_result(messages, "fixture-0", "return 1")
            path = str(self.repo / "withheld-fixture.txt")
        elif index == 2:
            check_result(messages, "fixture-1", DENIED)
            path = "README.md"
        elif index == 3:
            check_result(messages, "fixture-2", "The example returns one.")
            return {"content": json.dumps(FINAL)}, "stop"
        else:
            raise ValueError("unexpected extra request")
        return {"tool_calls": [{"index": 0, "id": f"fixture-{index}", "type": "function",
                                "function": {"name": "read",
                                             "arguments": json.dumps({"file_path": path})}}]}, "tool_calls"


def run(binary):
    rec = Recorder()
    with tempfile.TemporaryDirectory(prefix="native-graceful-fixture-") as directory:
        root = Path(directory)
        root.chmod(0o755)
        repo = root / "repo"
        repo.mkdir(mode=0o755)
        for name, text in SOURCES.items():
            f = repo / name
            f.write_text(text)
            f.chmod(0o444)
        home = root / "home"
        home.mkdir(mode=0o700)
        custody = root / "custody"
        custody.mkdir(mode=0o700)
        provider = Provider(repo)
        upstream = serve(provider, request_limit=REQUEST_BYTES)
        budget = RepositoryBudget(rec, output_cap=65536, max_requests=4)
        relay = repository_server(budget, custody, mock_port=upstream.server_port, repo=repo)
        servers = (upstream, relay)
        threads = [threading.Thread(target=s.serve_forever, daemon=True) for s in servers]
        plugin = root / "guard.mjs"
        shutil.copyfile(Path(__file__).with_name("guard.mjs"), plugin)
        plugin.chmod(0o444)
        patch = root / "review.patch.yml"
        patch.write_text(review_profile(relay.server_port, output_cap=65536) +
                         "\n- insert:\n    - id: fixture-denial\n      name: " + json.dumps(str(plugin)) + "\n")
        patch.chmod(0o444)
        subprocess.run(["sudo", "-n", "chown", "nobody", str(home)], check=True)
        for t in threads:
            t.start()
        try:
            env = {"PATH": os.environ["PATH"], "HOME": str(home), "DSH_HOME": str(home / ".dsh"),
                   "DSH_MOCK_KEY": "loopback-only", "LANG": "C.UTF-8", "CI": "true",
                   "DSH_PERMISSION_MODE": "read-only", "DSH_TELEMETRY_MODE": "DISABLED"}
            proc = rec.run(["sudo", "-n", "-u", "nobody", "--", "env", "-i",
                            *[f"{k}={v}" for k, v in env.items()], binary, "headless",
                            "--patch", str(patch), "--json", "--permission-mode", "read-only",
                            "--approval-policy", "never", "Synthetic read-only evidence review."],
                           cwd=repo, env={"PATH": os.environ["PATH"]}, timeout=90)
        finally:
            for server, thread in zip(servers, threads):
                server.shutdown()
                server.server_close()
                thread.join(3)
            subprocess.run(["sudo", "-n", "rm", "-rf", "--", str(home)], check=True)
        assert not provider.errors, provider.errors
        assert native_completed(rec.events, proc.returncode, True), proc.stderr[-1000:]
        assert json.loads(rec.events[-1][1]["text"]) == FINAL
        assert provider.count == 4 and not budget.failed
        results = {e.get("callId"): e for _, e in rec.events if e.get("type") == "tool_result"}
        assert set(results) == {"fixture-0", "fixture-1", "fixture-2"}
        denial = results["fixture-1"]
        assert DENIED in json.dumps(denial)
        assert SENTINEL not in json.dumps(rec.events)
        assert {f.name: f.read_text() for f in repo.iterdir()} == SOURCES
        assert not (repo / "withheld-fixture.txt").exists()
        rows = []
        for turn in custody.iterdir():
            wire = (turn / "provider-request.json").read_bytes()
            response = (turn / "provider-response.sse").read_bytes()
            reservation = json.loads((turn / "dispatch-reservation.json").read_bytes())
            terminal = json.loads((turn / "wire-terminal.json").read_bytes())
            assert reservation["wire_sha256"] == hashlib.sha256(wire).hexdigest()
            assert terminal["response_sha256"] == hashlib.sha256(response).hexdigest()
            assert terminal["bytes"] == len(response)
            assert terminal["http"] == 200 and terminal["stream_done"] and not terminal["truncated"]
            assert terminal["downstream_delivery"] == "WRITTEN"
            assert SENTINEL.encode() not in wire
            rows.append(terminal)
        assert len(rows) == 4
        finals = sum((t / "provider-final.json").exists() for t in custody.iterdir())
        assert finals == 1
        return {"native_exit": proc.returncode, "completed": True, "provider_responses": len(rows),
                "correlated_tool_results": len(results), "denial_status": denial.get("status"),
                "denial_message_delivered": True, "withheld_content_absent": True, "withheld_file_not_materialized": True,
                "allowed_read_after_denial": True, "final_receipts": finals,
                "source_unchanged": True, "receipt_hashes_verified": True,
                "external_inference": 0}


if __name__ == "__main__":
    print(json.dumps(run(str(Path(sys.argv[1]).resolve(strict=True))), indent=2))
