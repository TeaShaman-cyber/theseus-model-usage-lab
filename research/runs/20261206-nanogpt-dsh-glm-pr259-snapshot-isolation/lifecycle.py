#!/usr/bin/env python3
"""Reuse the established lifecycle recorder with this run's private runtime."""
import importlib.util
from pathlib import Path
import sys

RUN_DIR = Path(__file__).resolve().parent
REPO_ROOT = RUN_DIR.parents[2]
BASE_RUN = REPO_ROOT / "research/runs/20261206-nanogpt-dsh-glm-pr259-repaired"
BASE_LIFECYCLE = BASE_RUN / "lifecycle.py"
RUNTIME = Path.home() / ".local/share/theseus-reviewer-live/nanogpt-dsh-glm-pr259-snapshot-isolation-20261206"


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in {"start", "exit"} or sys.argv[2] != "live":
        raise SystemExit("usage: lifecycle.py start|exit live")
    spec = importlib.util.spec_from_file_location("theseus_glm_pr259_base_lifecycle", BASE_LIFECYCLE)
    if spec is None or spec.loader is None:
        raise RuntimeError("base_lifecycle_unavailable")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    module.BASE = RUNTIME
    module.emit(sys.argv[1], sys.argv[2])


if __name__ == "__main__":
    main()
