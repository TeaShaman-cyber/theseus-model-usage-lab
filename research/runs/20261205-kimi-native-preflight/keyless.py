"""Exercise the official Kimi CLI with no external inference or credentials."""
import http.server
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import threading

MARKER = "SYNTHETIC_HISTORY_FIXTURE"
FINAL = {"findings": [], "unresolved": []}
SOURCE = "def example():\n    return 17\n"


def run(binary):
    received, errors = [], []

    class Mock(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            try:
                data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                received.append(data)
                assert {x["function"]["name"] for x in data.get("tools", [])} == {"ReadFile", "Grep", "Glob"}
                if len(received) == 1:
                    items = [("ReadFile", {"path": "repo/fixture.py"}),
                             ("Grep", {"pattern": "example", "path": "repo"}),
                             ("Glob", {"pattern": "*.py", "directory": str(repo)})]
                    calls = [{"index": j, "id": f"fixture-{j}", "type": "function",
                              "function": {"name": name, "arguments": json.dumps(args)}}
                             for j, (name, args) in enumerate(items)]
                    delta = {"role": "assistant", "reasoning_content": MARKER, "tool_calls": calls}
                    finish = "tool_calls"
                elif len(received) == 2:
                    tools = [m for m in data["messages"] if m["role"] == "tool"]
                    assert {m["tool_call_id"] for m in tools} == {"fixture-0", "fixture-1", "fixture-2"}, "tool correlation"
                    assert all("fixture.py" in str(m.get("content")) or "return 17" in str(m.get("content")) for m in tools), "fixture evidence"
                    assert any(m.get("reasoning_content") == MARKER for m in data["messages"] if m["role"] == "assistant"), "reasoning history"
                    delta = {"role": "assistant", "content": json.dumps(FINAL)}
                    finish = "stop"
                else:
                    raise ValueError("unexpected request")

                def event(value, reason=None):
                    return ("data: " + json.dumps({"id": "mock-fixture", "object": "chat.completion.chunk",
                        "created": 1, "model": "moonshotai/kimi-k2.7-code",
                        "choices": [{"index": 0, "delta": value, "finish_reason": reason}]}) + "\n\n").encode()

                body = event(delta) + event({}, finish) + b"data: [DONE]\n\n"
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            except Exception as exc:
                errors.append(str(exc))
                self.send_error(400)

    with tempfile.TemporaryDirectory(prefix="kimi-keyless-fixture-") as directory:
        root = pathlib.Path(directory)
        root.chmod(0o755)
        exe = root / "kimi"
        shutil.copy2(binary, exe)
        exe.chmod(0o555)
        work = root / "work"
        work.mkdir()
        repo = work / "repo"
        repo.mkdir()
        fixture = repo / "fixture.py"
        fixture.write_text(SOURCE)
        fixture.chmod(0o444)
        repo.chmod(0o555)
        home = root / "home"
        home.mkdir(mode=0o700)
        subprocess.run(["sudo", "-n", "chown", "nobody", str(home), str(work)], check=True)
        (root / "agent.yaml").write_text('version: 1\nagent:\n  name: review-fixture\n  system_prompt_path: ./system.md\n  tools:\n    - "kimi_cli.tools.file:ReadFile"\n    - "kimi_cli.tools.file:Grep"\n    - "kimi_cli.tools.file:Glob"\n')
        (root / "system.md").write_text("Review the synthetic repository in repo/. Use only the provided tools. Return JSON.")
        (root / "skills").mkdir()
        with http.server.HTTPServer(("127.0.0.1", 0), Mock) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            config = {"default_model": "fixture", "default_thinking": True, "telemetry": False,
                      "providers": {"local": {"type": "openai_legacy", "base_url": f"http://127.0.0.1:{server.server_port}/v1",
                                             "api_key": "loopback-fixture", "reasoning_key": "reasoning_content"}},
                      "models": {"fixture": {"provider": "local", "model": "moonshotai/kimi-k2.7-code",
                                             "max_context_size": 262144, "capabilities": ["always_thinking"]}}}
            (root / "config.json").write_text(json.dumps(config))
            try:
                proc = subprocess.run(["sudo", "-n", "-u", "nobody", "--", "env", "-i",
                    f"HOME={home}", "PATH=/usr/local/bin:/usr/bin:/bin", "LANG=C.UTF-8", "CI=true",
                    str(exe), "--config-file", str(root / "config.json"), "--agent-file", str(root / "agent.yaml"),
                    "--skills-dir", str(root / "skills"), "--work-dir", str(work), "--print", "--output-format", "stream-json",
                    "-p", "Inspect the fixture under repo/."], cwd=work, capture_output=True, text=True, timeout=60)
                if proc.returncode != 0 or errors:
                    raise RuntimeError(json.dumps({"exit":proc.returncode,"requests":len(received),"errors":errors,
                                                   "stderr_tail":proc.stderr[-1200:]}))
                events = [json.loads(line) for line in proc.stdout.splitlines() if line.startswith("{")]
                assert len(received) == 2
                assert any("findings" in str(e.get("content")) for e in events if e.get("role") == "assistant")
                assert fixture.read_text() == SOURCE
                return {"native_exit":proc.returncode,"requests":2,"tools":3,
                        "reasoning_roundtrip":True,"source_unchanged":True,
                        "external_inference":0,"qualification":"NATIVE_KEYLESS_ONLY"}
            finally:
                server.shutdown()
                thread.join(3)
                subprocess.run(["sudo", "-n", "chown", "-R", "exedev", str(home)], check=True)
                subprocess.run(["sudo", "-n", "chown", "exedev", str(work)], check=True)


if __name__ == "__main__":
    print(json.dumps(run(pathlib.Path(sys.argv[1]).resolve(strict=True)), sort_keys=True))
