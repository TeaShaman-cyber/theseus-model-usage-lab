"""Generate an inert numbered presentation runner from the verified parent."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PARENT = ROOT.parent / "20261201-reviewer-independent" / "run.py.txt"
PIN = "440ff9ae1f285e7a017cdaa4341cf45b70fa96b355b446ee4b0e77d668972858"


def prepare():
    source = PARENT.read_text()
    old = 'prompt=(INPUT/"protocol.txt").read_text()+json.dumps(context,sort_keys=True,separators=(",",":"),ensure_ascii=False)+"\\n"'
    if source.count(old) != 1:
        raise ValueError("parent runner drift")
    source = source.replace("from historical import agent", "from historical import agent\nfrom anchor_evidence import numbered_prompt")
    source = source.replace(old, 'prompt=numbered_prompt(context,(INPUT/"protocol.txt").read_text())')
    source = source.replace("770d44622e0c68bdb02c211e2d39eacbf83ea0f3d92229723922e5e30e7b3a15", PIN)
    return source


if __name__ == "__main__":
    print(prepare(), end="")
