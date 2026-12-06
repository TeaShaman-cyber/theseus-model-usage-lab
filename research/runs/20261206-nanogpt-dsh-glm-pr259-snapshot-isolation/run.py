#!/usr/bin/env python3
"""Snapshot-isolated rerun of the frozen GLM PR259 review assignment."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

RUN_DIR = Path(__file__).resolve().parent
REPO_ROOT = RUN_DIR.parents[2]
sys.path.insert(0, str(REPO_ROOT / "research" / "deepseek-harness"))

from repository_review import (  # noqa: E402
    copy_snapshot_for_qa,
    read_manifest_sources,
    seal_snapshot,
    snapshot_status,
)

METADATA = json.loads((RUN_DIR / "plan.json").read_bytes())
RUN_ID = "nanogpt-dsh-glm-pr259-snapshot-isolation-20261206"
BASE_RUN_REL = "research/runs/20261206-nanogpt-dsh-glm-pr259-repaired"
if METADATA.get("run_id") != RUN_ID or METADATA.get("base_run") != BASE_RUN_REL:
    raise ValueError("snapshot_run_identity_mismatch")
BASE_RUN = REPO_ROOT / BASE_RUN_REL
BASE_RUNTIME = (Path.home() / ".local/share/theseus-reviewer-live"
                / "nanogpt-dsh-glm-pr259-repaired-20261206")
RUNTIME = Path.home() / ".local/share/theseus-reviewer-live" / RUN_ID
PYCACHE = Path.home() / ".cache/theseus-reviewer-pycache" / RUN_ID
PREFLIGHT_TMP = Path.home() / ".cache/theseus-snapshot-preflight"
BASE_RUNNER_PATH = BASE_RUN / "run.py"
BASE_PLAN_PATH = BASE_RUN / "plan.json"
BASE_ASSIGNMENT_PATH = BASE_RUN / "assignment.txt"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    temporary = path.with_name(path.name + ".tmp")
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2).encode() + b"\n"
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        directory_fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    except BaseException:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
        raise


def configuration():
    plan_bytes = BASE_PLAN_PATH.read_bytes()
    assignment_bytes = BASE_ASSIGNMENT_PATH.read_bytes()
    if digest(plan_bytes) != METADATA["base_plan_sha256"]:
        raise ValueError("base_plan_hash_mismatch")
    if digest(assignment_bytes) != METADATA["base_assignment_sha256"]:
        raise ValueError("base_assignment_hash_mismatch")
    plan = json.loads(plan_bytes)
    manifest = json.dumps(plan["source"], sort_keys=True, separators=(",", ":")).encode()
    if digest(manifest) != METADATA["source_manifest_sha256"]:
        raise ValueError("source_manifest_hash_mismatch")
    if plan["model"] != METADATA["model"] or plan["provider"] != METADATA["provider"]:
        raise ValueError("model_profile_mismatch")
    plan = dict(plan)
    plan["run_id"] = RUN_ID
    plan["intervention"] = METADATA["intervention"]
    plan["snapshot_policy"] = METADATA["snapshot_policy"]
    return plan, assignment_bytes.decode("utf-8")


def load_base_runner(runtime):
    plan, assignment = configuration()
    spec = importlib.util.spec_from_file_location(
        "theseus_glm_pr259_base_runner", BASE_RUNNER_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError("base_runner_unavailable")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    module.BASE = BASE_RUN
    module.PLAN = plan
    module.PROMPT = assignment
    module.RUNTIME = Path(runtime)
    module._base_materialize = module.materialize
    module._snapshot_initial = None
    module._snapshot_status = None
    module._qa_repo = None
    return module


def ensure_private_directories():
    for path in (PYCACHE.parent, PYCACHE, PREFLIGHT_TMP):
        if path.is_symlink():
            raise ValueError("private_runtime_directory_must_not_be_symlink")
        path.mkdir(parents=True, mode=0o700, exist_ok=True)
        path.chmod(0o700)


def ensure_runtime():
    donor = BASE_RUNTIME / "source.git"
    if not donor.is_dir():
        raise FileNotFoundError("verified base source.git is unavailable")
    link = RUNTIME / "source.git"
    if RUNTIME.exists() or RUNTIME.is_symlink():
        if RUNTIME.is_symlink() or not RUNTIME.is_dir():
            raise FileExistsError("snapshot-isolation runtime is not a real directory")
        if not link.is_symlink() or link.resolve() != donor.resolve():
            raise FileExistsError("snapshot-isolation source.git link mismatch")
        if (RUNTIME / "live").exists():
            raise FileExistsError("snapshot-isolation run already exists; inspect before reuse")
        allowed = {"source.git", "start.json", "start-telemetry.json"}
        unexpected = sorted(p.name for p in RUNTIME.iterdir() if p.name not in allowed)
        if unexpected:
            raise FileExistsError("snapshot-isolation runtime has unexpected entries")
        return
    RUNTIME.mkdir(parents=True, mode=0o700)
    link.symlink_to(donor, target_is_directory=True)


def python_import_canary(root, *, bytecode_disabled):
    env = {key: value for key, value in os.environ.items()
           if key not in {"PYTHONDONTWRITEBYTECODE", "PYTHONPYCACHEPREFIX", "PYTHONPATH"}}
    env["PYTHONPATH"] = str(root)
    if bytecode_disabled:
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["PYTHONPYCACHEPREFIX"] = str(PYCACHE)
    subprocess.run(
        [sys.executable, "-c",
         "from session_search.search import query_tokens; assert query_tokens('Exact TEXT') == ['exact', 'text']"],
        env=env, check=True, capture_output=True, text=True, timeout=30)
    caches = sorted(
        p.relative_to(root).as_posix()
        for p in root.rglob("*")
        if (p.is_dir() and p.name == "__pycache__")
        or (p.is_file() and p.suffix == ".pyc")
    )
    if caches:
        raise RuntimeError("python_bytecode_written_into_snapshot:" + ",".join(caches[:8]))
    return {"import": "PASS", "bytecode_files": 0, "bytecode_disabled": bytecode_disabled}


def prepare_snapshot(module, repo):
    module._base_materialize(repo)
    original = seal_snapshot(repo, module.PLAN["source"])
    qa_repo = repo.parent / "qa-repo"
    copy_snapshot_for_qa(repo, module.PLAN["source"], qa_repo)
    qa_sources = read_manifest_sources(qa_repo, module.PLAN["source"])
    if qa_sources != original:
        raise ValueError("qa_copy_manifest_mismatch")
    model_import = python_import_canary(repo, bytecode_disabled=False)
    qa_import = python_import_canary(qa_repo, bytecode_disabled=True)
    module._snapshot_initial = original
    module._qa_repo = qa_repo
    module._snapshot_status = snapshot_status(repo, module.PLAN["source"], original)
    if not module._snapshot_status["verified"]:
        raise RuntimeError("snapshot_preflight_integrity_failed")
    preflight = {
        "status": "PASS",
        "manifest_file_count": len(original),
        "manifest_sha256": METADATA["source_manifest_sha256"],
        "model_snapshot": {"path": str(repo), "read_only": True, **model_import},
        "qa_copy": {"path": str(qa_repo), "file_count": len(qa_sources),
                    "writable": True, **qa_import},
        "separate_paths": repo.resolve() != qa_repo.resolve(),
    }
    output = module.RUNTIME / "live"
    atomic_json(output / "snapshot-preflight.json", preflight)
    workspace_path = output / "workspace.json"
    if workspace_path.exists():
        workspace = json.loads(workspace_path.read_bytes())
        workspace.update({"model_snapshot": str(repo), "qa_copy": str(qa_repo),
                          "snapshot_policy": METADATA["snapshot_policy"]})
        atomic_json(workspace_path, workspace)
    return original


def patch_runner(module):
    def materialize(repo):
        return prepare_snapshot(module, repo)

    def sources(repo):
        state = snapshot_status(repo, module.PLAN["source"], module._snapshot_initial)
        module._snapshot_status = state
        if not state["verified"]:
            return {}
        return read_manifest_sources(repo, module.PLAN["source"])

    def native(repo, home, patch, rec, prompt, session, timeout):
        node = shutil.which("node")
        if not node:
            raise RuntimeError("node_unavailable")
        env = {
            "PATH": str(Path(node).parent) + ":/usr/bin:/bin",
            "HOME": str(home),
            "DSH_HOME": str(home / ".dsh"),
            "DSH_MOCK_KEY": "loopback-only",
            "LANG": "C.UTF-8",
            "DSH_PERMISSION_MODE": "read-only",
            "DSH_TELEMETRY_MODE": "DISABLED",
            "CI": "true",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONPYCACHEPREFIX": str(PYCACHE),
        }
        command = [
            "sudo", "-n", "-u", "nobody", "--", "env", "-i",
            *[f"{key}={value}" for key, value in env.items()],
            module.BINARY, "headless", "--patch", str(patch), "--json",
            "--permission-mode", "read-only", "--approval-policy", "never",
            *(["--session-id", session] if session else []), prompt,
        ]
        return rec.run(command, cwd=repo,
                       env={"PATH": os.environ["PATH"]}, timeout=timeout)

    module.materialize = materialize
    module.sources = sources
    module.native = native


def update_final_receipt(module):
    output = module.RUNTIME / "live"
    receipt_path = output / "experiment-receipt.json"
    if receipt_path.exists():
        receipt = json.loads(receipt_path.read_bytes())
    else:
        receipt = {"status": "INCOMPLETE", "failure": "runner_receipt_missing"}
    workspace_path = output / "workspace.json"
    if not workspace_path.exists():
        receipt.update({
            "status": "INCOMPLETE",
            "failure": receipt.get("failure") or "workspace_receipt_missing",
            "snapshot_run_plan_sha256": digest((RUN_DIR / "plan.json").read_bytes()),
            "snapshot_policy": METADATA["snapshot_policy"],
        })
        atomic_json(receipt_path, receipt)
        return receipt
    workspace = json.loads(workspace_path.read_bytes())
    workspace_value = workspace.get("path")
    state = {"verified": False, "reason": "snapshot_preflight_incomplete", "details": {}}
    qa_copy_path = None
    if isinstance(workspace_value, str):
        workspace_root = Path(workspace_value).resolve()
        if (workspace_root.parent == Path("/var/tmp").resolve()
                and workspace_root.name.startswith("dsh-retained-review-")):
            repo = workspace_root / "repo"
            qa_repo = workspace_root / "qa-repo"
            if (workspace.get("model_snapshot") == str(repo)
                    and module._snapshot_initial is not None):
                state = snapshot_status(
                    repo, module.PLAN["source"], module._snapshot_initial)
                if qa_repo.is_dir() and qa_repo.parent == workspace_root:
                    qa_copy_path = str(qa_repo)
    receipt.update({
        "snapshot_integrity": state,
        "snapshot_policy": METADATA["snapshot_policy"],
        "snapshot_run_plan_sha256": digest((RUN_DIR / "plan.json").read_bytes()),
        "base_plan_sha256": METADATA["base_plan_sha256"],
        "qa_copy_path": qa_copy_path,
        "source_unchanged": state["verified"],
    })
    if not state["verified"]:
        receipt["status"] = "INCOMPLETE"
        receipt["failure"] = "snapshot_integrity"
        receipt.pop("review", None)
        receipt.pop("final_text", None)
    atomic_json(receipt_path, receipt)
    atomic_json(output / "snapshot-validation.json", state)
    return receipt


def preflight():
    plan, _ = configuration()
    ensure_private_directories()
    with tempfile.TemporaryDirectory(
            prefix="theseus-snapshot-preflight-", dir=PREFLIGHT_TMP) as tmp:
        runtime = Path(tmp) / "runtime"
        runtime.mkdir(mode=0o700)
        (runtime / "source.git").symlink_to(
            BASE_RUNTIME / "source.git", target_is_directory=True)
        module = load_base_runner(runtime)
        repo = Path(tmp) / "model-repo"
        original = prepare_snapshot(module, repo)
        status = snapshot_status(repo, plan["source"], original)
        if not status["verified"]:
            raise RuntimeError("snapshot_preflight_integrity_failed")
        qa_sources = read_manifest_sources(module._qa_repo, plan["source"])
        return {
            "status": "PASS",
            "source_files": len(original),
            "model_snapshot_read_only": True,
            "model_import": "PASS",
            "model_bytecode_files": 0,
            "qa_copy_separate": module._qa_repo.resolve() != repo.resolve(),
            "qa_copy_files": len(qa_sources),
            "qa_import": "PASS",
            "qa_bytecode_files": 0,
            "snapshot_status": status,
        }


def run():
    ensure_private_directories()
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    os.environ["PYTHONPYCACHEPREFIX"] = str(PYCACHE)
    ensure_runtime()
    module = load_base_runner(RUNTIME)
    patch_runner(module)
    output = RUNTIME / "live"
    try:
        module.run()
    except Exception as exc:
        receipt = {
            "status": "INCOMPLETE",
            "failure": type(exc).__name__,
            "snapshot_policy": METADATA["snapshot_policy"],
            "snapshot_run_plan_sha256": digest((RUN_DIR / "plan.json").read_bytes()),
        }
        atomic_json(output / "experiment-receipt.json", receipt)
    receipt = update_final_receipt(module)
    return receipt["status"] == "COMPLETED"


if __name__ == "__main__":
    if sys.argv[1:] == ["--preflight"]:
        print(json.dumps(preflight(), ensure_ascii=False, indent=2, sort_keys=True))
        raise SystemExit(0)
    if sys.argv[1:] == ["--prepare-runtime"]:
        ensure_runtime()
        print(json.dumps({"status": "PREPARED", "runtime": str(RUNTIME),
                          "source_git": str((RUNTIME / "source.git").resolve())},
                         ensure_ascii=False, sort_keys=True))
        raise SystemExit(0)
    if sys.argv[1:]:
        raise SystemExit("usage: run.py [--preflight|--prepare-runtime]")
    raise SystemExit(0 if run() else 1)
