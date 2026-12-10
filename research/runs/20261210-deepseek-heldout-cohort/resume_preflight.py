"""One bounded pre-dispatch repair for retained #39 phase-2 state.

This does not change model-visible source, assignment, DSH profile or cohort
runner. It only restores execute/traverse permission on the supervisor-owned
retained root after phase 1 deliberately returned it to 0700.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import stat
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cohort_live


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def repair_state(state: Path, case_id: str) -> dict:
    state = Path(state)
    if (state / "phase2").exists():
        raise ValueError("phase2 state already exists; repair is pre-dispatch only")
    for required in ("runtime.json", "checkpoint.json", "phase1/result.json"):
        if not (state / required).is_file():
            raise ValueError("missing retained prerequisite: " + required)

    runtime = json.loads((state / "runtime.json").read_bytes())
    checkpoint = json.loads((state / "checkpoint.json").read_bytes())
    phase1_path = state / "phase1/result.json"
    phase1 = json.loads(phase1_path.read_bytes())
    phase1_sha = digest(phase1_path)

    if checkpoint.get("phase1_sha256") != phase1_sha:
        raise ValueError("phase1/checkpoint digest mismatch")
    if not cohort_live.clean_budget_stop(phase1):
        raise ValueError("phase1 is not an eligible clean budget stop")

    root = Path(runtime["root"])
    info = root.lstat()
    if not stat.S_ISDIR(info.st_mode) or root.is_symlink():
        raise ValueError("invalid retained root")
    before = stat.S_IMODE(info.st_mode)
    if before != 0o700:
        raise ValueError("unexpected retained root mode")

    provider_requests = list((state / "phase2").glob("**/provider-request.json")) if (state / "phase2").exists() else []
    if provider_requests:
        raise ValueError("phase2 provider request already exists")

    root.chmod(0o755)
    after = stat.S_IMODE(root.stat().st_mode)
    if after != 0o755:
        raise ValueError("retained root permission repair failed")

    return {
        "schema": "theseus-deepseek-heldout-resume-preflight-v1",
        "case_id": case_id,
        "phase1_sha256": phase1_sha,
        "checkpoint_sha256": digest(state / "checkpoint.json"),
        "runner_sha256": hashlib.sha256((HERE / "cohort_live.py").read_bytes()).hexdigest(),
        "provider_requests_before_repair": 0,
        "before_mode": format(before, "04o"),
        "after_mode": format(after, "04o"),
        "repair": "retained_root_traverse_permission_only",
        "epoch_ns": time.time_ns(),
    }


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        raise SystemExit("usage: resume_preflight.py CASE_ID")
    case_id = argv[1]
    state = cohort_live._runtime_case_dir(case_id)
    receipt = repair_state(state, case_id)
    path = state / "resume-repair.json"
    with path.open("x") as handle:
        json.dump(receipt, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")
    print(json.dumps(receipt, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
