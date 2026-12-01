"""Generate a prospective standards-context arm from the frozen numbered arm."""
import hashlib
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parent.parent
sys.path.insert(0, str(RESEARCH / "deepseek-harness"))
from anchor_evidence import numbered_prompt

BASE = "440ff9ae1f285e7a017cdaa4341cf45b70fa96b355b446ee4b0e77d668972858"
PARENT = HERE.parent / "20261201-reviewer-numbered-pilot" / "run.py.txt"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def generate():
    packet = HERE.parent / "20261201-reviewer-http-transfer"
    original = json.loads((packet / "inputs/http-a-old.json").read_bytes())
    prompt = numbered_prompt(original, (packet / "protocol.txt").read_text())
    if digest(prompt.encode()) != BASE:
        raise ValueError("numbered control drift")
    appendix = (HERE / "standards.txt").read_text()
    candidate = prompt + "\n" + appendix
    source = PARENT.read_text()
    old = 'prompt=numbered_prompt(context,(INPUT/"protocol.txt").read_text())'
    if source.count(old) != 1 or source.count(BASE) != 1:
        raise ValueError("parent runner drift")
    updated = old + '\n    prompt+='+repr('\n')+'+(BASE/"standards.txt").read_text()'
    source = source.replace(old, updated).replace(BASE, digest(candidate.encode()))
    compile(source, "run.py.txt", "exec")
    return source, {"baseline_sha256": BASE, "candidate_sha256": digest(candidate.encode()),
                    "appendix_sha256": digest(appendix.encode()),
                    "baseline_bytes": len(prompt.encode()),
                    "candidate_bytes": len(candidate.encode())}


if __name__ == "__main__":
    runner, metadata = generate()
    if sys.argv[1:] == ["--metadata"]:
        print(json.dumps(metadata, sort_keys=True, indent=2))
    elif not sys.argv[1:]:
        print(runner, end="")
    else:
        raise SystemExit("unknown argument")
