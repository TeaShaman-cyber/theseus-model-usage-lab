"""Small targeted mutation suite; run in fresh temporary interpreters."""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MUTANTS = [
    ("type(cursor) is not int", "not isinstance(cursor, int)"),
    ("cursor < 0", "cursor < -1"),
    ("len(values) > 1", "len(values) > 2"),
    ("known_cache > prompt", "known_cache > prompt + 2"),
    ("prompt + output != total", "prompt + output > total"),
    ("prompt - known_cache", "prompt + known_cache"),
    ("(inp or 0) + known_cache", "(inp or 0) - known_cache"),
    (
        "minimum_prompt + (output or 0) > total",
        "minimum_prompt + (output or 0) > total + 1",
    ),
    ("snapshot = deepcopy(raw)", "snapshot = raw"),
    ("return next(iter(values), None)", "return next(iter(values), 0)"),
]


def main() -> None:
    source = (ROOT / "usage.py").read_text()
    for old, new in MUTANTS:
        if source.count(old) != 1:
            raise RuntimeError(f"mutation target changed: {old}")
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "usage.py").write_text(source.replace(old, new, 1))
            shutil.copy(ROOT / "test_usage.py", root)
            run = subprocess.run(
                [sys.executable, "-B", "-m", "unittest", "-q"],
                cwd=root,
                capture_output=True,
                text=True,
                check=False,
            )
            if run.returncode != 1 or "FAIL:" not in run.stderr:
                raise RuntimeError(f"survived or invalid mutation: {old}\n{run.stderr}")
            print(f"KILLED {old}")


if __name__ == "__main__":
    main()
