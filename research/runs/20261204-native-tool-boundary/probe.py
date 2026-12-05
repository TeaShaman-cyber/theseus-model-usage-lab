"""Loopback-only DSH control: missing evidence versus policy rejection."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading

from repository_relay import RepositoryBudget, repository_server, REQUEST_BYTES
from repository_review import review_profile
from reviewer_telemetry import Recorder, native_completed
from smoke import check_result, serve

FINAL = {"findings": [], "unresolved": ["Synthetic missing evidence control"]}
SOURCE = "def example():\n    return 1\n"


class Provider:
    def __init__(self, mode, outside):
        self.mode = mode
        self.outside = outside
        self.count = 0
        self.errors = []
        self.missing_result = False

    def next(self, body):
        index = self.count
        self.count += 1
        if index == 0:
            tool, args = "read", {"file_path": "module.py"}
        elif index == 1:
            check_result(body["messages"], "fixture-0", "return 1")
            if self.mode == "missing":
                tool, args = "read", {"file_path": "absent-fixture.txt"}
            else:
                tool, args = "glob", {"path": str(self.outside), "pattern": "*.txt"}
        elif index == 2 and self.mode == "missing":
            result = check_result(body["messages"], "fixture-1", None)
            text = json.dumps(result, ensure_ascii=False).lower()
            if "absent-fixture.txt" not in text and "not found" not in text and "no such file" not in text:
                raise ValueError("missing-file evidence not recognized")
            self.missing_result = True
            return {"content": json.dumps(FINAL)}, "stop"
        else:
            raise ValueError("unexpected extra request")
        return {"tool_calls": [{"index": 0, "id": f"fixture-{index}", "type": "function",
                                "function": {"name": tool, "arguments": json.dumps(args)}}]}, "tool_calls"


def run(binary, mode):
    rec = Recorder()
    with tempfile.TemporaryDirectory(prefix="native-boundary-fixture-") as directory:
        root = Path(directory)
        root.chmod(0o755)
        repo = root / "repo"
        repo.mkdir(mode=0o755)
        (repo / "module.py").write_text(SOURCE)
        (repo / "module.py").chmod(0o444)
        outside = root / "excluded-fixture"
        outside.mkdir(mode=0o700)
        home = root / "home"
        home.mkdir(mode=0o700)
        custody = root / "custody"
        custody.mkdir(mode=0o700)
        provider = Provider(mode, outside)
        upstream = serve(provider, request_limit=REQUEST_BYTES)
        budget = RepositoryBudget(rec, output_cap=65536, max_requests=3)
        relay = repository_server(budget, custody, mock_port=upstream.server_port, repo=repo)
        servers = (upstream, relay)
        threads = [threading.Thread(target=s.serve_forever, daemon=True) for s in servers]
        patch = root / "review.patch.yml"
        patch.write_text(review_profile(relay.server_port, output_cap=65536))
        patch.chmod(0o644)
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
                            "--approval-policy", "never", "Synthetic read-only repository review."],
                           cwd=repo, env={"PATH": os.environ["PATH"]}, timeout=90)
        finally:
            for server, thread in zip(servers, threads):
                server.shutdown()
                server.server_close()
                thread.join(3)
            subprocess.run(["sudo", "-n", "rm", "-rf", "--", str(home)], check=True)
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
            rows.append(terminal)
        assert not provider.errors
        assert list(repo.iterdir()) == [repo / "module.py"] and (repo / "module.py").read_text() == SOURCE
        assert not list(outside.iterdir())
        executed = [e.get("callId") for _, e in rec.events if e.get("type") == "tool_call"]
        complete = native_completed(rec.events, proc.returncode, True)
        if mode == "missing":
            assert complete and provider.count == 3 and provider.missing_result
            assert executed == ["fixture-0", "fixture-1"]
            assert json.loads(rec.events[-1][1]["text"]) == FINAL
            assert all(t["downstream_delivery"] == "WRITTEN" for t in rows)
        else:
            assert not complete and proc.returncode != 0 and provider.count == 2
            assert executed == ["fixture-0"]
            assert budget.failed
            failed = [t for t in rows if t["downstream_delivery"] == "FAILED"]
            assert len(failed) == 1 and failed[0]["transport_error_class"] == "ToolPolicyError"
        assert len(rows) == provider.count
        return {"mode": mode, "native_exit": proc.returncode, "completed": complete,
                "provider_responses": len(rows), "executed_calls": len(executed),
                "missing_result_delivered": provider.missing_result,
                "policy_rejections": sum(t.get("transport_error_class") == "ToolPolicyError" for t in rows),
                "final_receipts": sum((t / "provider-final.json").exists() for t in custody.iterdir()),
                "source_unchanged": True, "receipt_hashes_verified": True,
                "external_inference": 0}


if __name__ == "__main__":
    print(json.dumps([run(str(Path(sys.argv[1]).resolve(strict=True)), mode)
                      for mode in ("missing", "excluded")], indent=2))
