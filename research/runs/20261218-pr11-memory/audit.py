"""Audit non-empty reasoning field continuity without exporting private content."""
from pathlib import Path
import json
import hashlib

def digest(s):
    return hashlib.sha256(s.encode()).digest()

def audit(root):
    data = {}
    for d in sorted((root / "data").iterdir()):
        receipt = json.loads((d/"result.json").read_bytes())
        dirs = {hashlib.sha256(p.read_bytes()).hexdigest():p.parent for p in (d/"turns").glob("*/provider-request.json")}
        history = []
        matched = blanks = different = 0
        for row in receipt["turns"]:
            p = dirs[row["request_sha256"]]
            request = json.loads((p/"provider-request.json").read_bytes())
            messages = [m for m in request["messages"] if m["role"]=="assistant"]
            assert len(messages)==len(history)
            if history:
                value = messages[-1].get("reasoning_content") or ""
                if history[-1]==digest(value):
                    if value: matched += 1
                    else: blanks += 1
                else: different += 1
            pieces = []
            for line in (p/"provider-response.sse").read_text().splitlines():
                if line.startswith("data: {"):
                    for c in json.loads(line[6:]).get("choices",[]):
                        delta = c.get("delta") or {}
                        pieces.append(delta.get("reasoning_content") or delta.get("reasoning") or "")
            history.append(digest("".join(pieces)))
        data[d.name] = dict(matched=matched, blank_both=blanks, different=different, tools=receipt["facts"])
    return data

if __name__=="__main__":
    root=Path(__file__).resolve().parent
    print(json.dumps({s:audit(root/s) for s in [".","budget","max_glm"] if (root/s/"results.json").exists()}))
