"""One practical advisory review of Dreaming Worker #144; no automatic decision."""
import json
import os
import subprocess
import sys
from pathlib import Path

from reviewer.matrix import ROSTER, request, verify_file, wait_ready
from reviewer.pilot import source_sha
from review_response import complete_review, focused_prompt

key = sys.argv[1]
model = ROSTER[key]
root = Path(os.environ["RUNNER_TEMP"]) / "reviewer-matrix"
weights = root / "weights.gguf"
url = f"https://huggingface.co/{model.repo}/resolve/{model.revision}/{model.filename}"
subprocess.run(["curl", "--fail", "--location", "--proto", "=https", "--proto-redir", "=https",
                "--max-time", "300", "--output", str(weights), url], check=True)
verify_file(weights, model)
server, = (root / "runtime").rglob("llama-server")
scope = Path(__file__).parent / "pr144"
text = (scope / "prompt.txt").read_text() + "\n" + (scope / "change.diff").read_text()
with (root / "receipt" / "server.log").open("w") as log:
    process = subprocess.Popen(
        [str(server), "-m", str(weights), "--host", "127.0.0.1", "--port", "18080",
         "-ngl", "0", "-t", "4", "-c", "4096", "-np", "1"],
        stdout=log, stderr=subprocess.STDOUT, cwd=server.parent,
    )
    try:
        wait_ready(process)
        def send(prompt, limit):
            return request("/v1/chat/completions", {
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0, "seed": 7, "max_tokens": limit, "stream": False,
            }, timeout=180)

        if key in ("qwen", "qwen-coder", "js-review"):
            mode = sys.argv[2] if len(sys.argv) == 3 else "focused"
            if mode not in ("focused", "witness"):
                raise ValueError("unknown mode")
            tasks = json.loads((scope / (mode + ".json")).read_text())
            response = [
                {"id": task["id"], "attempts": complete_review(send, focused_prompt(task) if mode == "focused" else task["question"] + "\n" + task["evidence"])}
                for task in tasks
            ]
        else:
            response = send(text, 512)
    finally:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
receipt = {"model": key, "weight_sha256": model.sha256, "source_sha": source_sha(),
           "target": "TeaShaman-cyber/theseus-dreaming-worker#144",
           "target_head": "91dbca837db6a10612ec484e3a3a50897f281053", "response": response}
(root / "receipt" / "review.json").write_text(json.dumps(receipt, indent=2))
print(json.dumps(receipt, indent=2))
