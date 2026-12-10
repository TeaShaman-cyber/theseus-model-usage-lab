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


def repair_patch_write_state(state: Path, case_id: str) -> dict:
    state = Path(state)
    phase2 = state / "phase2"
    if not phase2.is_dir():
        raise ValueError("expected failed phase2 pre-dispatch directory")
    provider_artifacts = []
    for name in (
        "dispatch-reservation.json",
        "provider-request.json",
        "provider-response.sse",
        "wire-terminal.json",
        "provider-final.json",
        "result.json",
    ):
        provider_artifacts.extend(phase2.rglob(name))
    if provider_artifacts:
        raise ValueError("phase2 provider or terminal artifact already exists")
    unexpected_files = [path for path in phase2.rglob("*") if path.is_file()]
    if unexpected_files:
        raise ValueError("unexpected file in failed phase2 preflight")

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
    root_before = stat.S_IMODE(info.st_mode)
    patch = root / "review.patch.yml"
    patch_info = patch.lstat()
    if not stat.S_ISREG(patch_info.st_mode) or patch.is_symlink():
        raise ValueError("invalid retained patch")
    patch_before = stat.S_IMODE(patch_info.st_mode)
    if root_before != 0o700 or patch_before != 0o444:
        raise ValueError("unexpected retained permissions")

    archive_root = state / "preflight-failures"
    archive_root.mkdir(mode=0o700, exist_ok=True)
    archived = archive_root / "phase2-patch-write-01"
    if archived.exists():
        raise ValueError("preflight failure archive already exists")
    phase2.rename(archived)

    root.chmod(0o755)
    patch.chmod(0o644)
    if stat.S_IMODE(root.stat().st_mode) != 0o755:
        raise ValueError("retained root permission repair failed")
    if stat.S_IMODE(patch.stat().st_mode) != 0o644:
        raise ValueError("retained patch permission repair failed")

    return {
        "schema": "theseus-deepseek-heldout-resume-preflight-v2",
        "case_id": case_id,
        "phase1_sha256": phase1_sha,
        "checkpoint_sha256": digest(state / "checkpoint.json"),
        "runner_sha256": hashlib.sha256((HERE / "cohort_live.py").read_bytes()).hexdigest(),
        "provider_requests_before_repair": 0,
        "root_before_mode": format(root_before, "04o"),
        "root_after_mode": "0755",
        "patch_before_mode": format(patch_before, "04o"),
        "patch_after_mode": "0644",
        "archived_preflight": str(archived.relative_to(state)),
        "repair": "retain_empty_phase2_and_restore_root_patch_write_permissions",
        "epoch_ns": time.time_ns(),
    }


def repair_combined_state(state: Path, case_id: str) -> dict:
    state = Path(state)
    if (state / "phase2").exists():
        raise ValueError("phase2 state already exists; combined repair is proactive only")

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
    patch = root / "review.patch.yml"
    patch_info = patch.lstat()
    if (not stat.S_ISDIR(info.st_mode) or root.is_symlink()
            or not stat.S_ISREG(patch_info.st_mode) or patch.is_symlink()):
        raise ValueError("invalid retained resume objects")
    root_before = stat.S_IMODE(info.st_mode)
    patch_before = stat.S_IMODE(patch_info.st_mode)
    if root_before != 0o700 or patch_before != 0o444:
        raise ValueError("unexpected retained resume permissions")

    root.chmod(0o755)
    patch.chmod(0o644)
    if stat.S_IMODE(root.stat().st_mode) != 0o755:
        raise ValueError("retained root permission repair failed")
    if stat.S_IMODE(patch.stat().st_mode) != 0o644:
        raise ValueError("retained patch permission repair failed")

    return {
        "schema": "theseus-deepseek-heldout-resume-preflight-v3",
        "case_id": case_id,
        "phase1_sha256": phase1_sha,
        "checkpoint_sha256": digest(state / "checkpoint.json"),
        "runner_sha256": hashlib.sha256((HERE / "cohort_live.py").read_bytes()).hexdigest(),
        "provider_requests_before_repair": 0,
        "root_before_mode": format(root_before, "04o"),
        "root_after_mode": "0755",
        "patch_before_mode": format(patch_before, "04o"),
        "patch_after_mode": "0644",
        "repair": "proactive_known_resume_permission_repairs",
        "epoch_ns": time.time_ns(),
    }


def main(argv: list[str]) -> int:
    if len(argv) not in (2, 3):
        raise SystemExit("usage: resume_preflight.py CASE_ID [patch-write|combined]")
    case_id = argv[1]
    state = cohort_live._runtime_case_dir(case_id)
    if len(argv) == 3:
        if argv[2] == "patch-write":
            receipt = repair_patch_write_state(state, case_id)
            path = state / "resume-repair-02.json"
        elif argv[2] == "combined":
            receipt = repair_combined_state(state, case_id)
            path = state / "resume-repair-combined.json"
        else:
            raise SystemExit("unknown repair mode")
    else:
        receipt = repair_state(state, case_id)
        path = state / "resume-repair.json"
    with path.open("x") as handle:
        json.dump(receipt, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")
    print(json.dumps(receipt, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
