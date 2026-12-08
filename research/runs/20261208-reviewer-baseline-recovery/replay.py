"""Replay retained local native review receipts into a separate private sidecar.

No model calls, no modifications to retained runs or source snapshots.
Use the previous replay's trusted path guards and the current strict snapshot
verifier. Output is a summary only; raw recovered finals stay private.
"""
import collections
import hashlib
import importlib.util
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
HARNESS = HERE.parents[1] / "deepseek-harness"
sys.path.insert(0, str(HARNESS))
from consultation import ROOT, directory
from repository_review import read_manifest_sources
from review_recovery import recover_run
from wire_debug import WireDebug, MAX_RESPONSE, encoded

COMPARE = HERE.parent / "20261206-stash-context-offload" / "compare.py"
spec = importlib.util.spec_from_file_location("retained_replay", COMPARE)
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path, limit):
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError("retained artifact exceeds bound")
    return data


def run():
    plans = {}
    for plan in HERE.parent.glob("*/plan.json"):
        if plan.is_symlink() or plan.parent.is_symlink():
            continue
        data = read(plan, MAX_RESPONSE)
        plans[digest(data)] = data
    rows = []
    for path in sorted(old.EVIDENCE_ROOT.glob("*/live/experiment-receipt.json")):
        row = {"run": path.parent.parent.name}
        try:
            ev = old._path_under(old.EVIDENCE_ROOT, path.parent,
                                 code="retained_run", kind="dir", private=True)
            rp = old._path_under(ev, path, code="receipt", kind="file", private=True)
            data = read(rp, MAX_RESPONSE)
            receipt = json.loads(data)
            row.update(original_receipt_sha256=digest(data),
                       original_status=receipt["status"])
            plan = json.loads(plans[receipt["plan_sha256"]])
            workspace = old._read_json(old._path_under(
                ev, ev/"workspace.json", code="workspace", kind="file"), "workspace")
            ws = old._private_named_directory(workspace["path"], old.WORKSPACE_ROOT,
                                              old.WORKSPACE_PREFIX, "workspace")
            repo = old._path_under(ws, ws/"repo", code="snapshot_repo", kind="dir")
            src = read_manifest_sources(repo, plan["source"])

            def load_turn(tid):
                if not isinstance(tid, str) or len(tid) != 64 or any(
                        c not in "0123456789abcdef" for c in tid):
                    raise ValueError("invalid turn id")
                turn = old._path_under(ev, ev/"turns"/tid, code="turn",
                                       kind="dir", private=True)
                return tuple(read(old._path_under(turn, turn/name,
                    code="capture", kind="file", private=True), MAX_RESPONSE)
                    for name in ("provider-request.json", "provider-response.sse",
                                 "wire-terminal.json"))

            row.update(recover_run(receipt, load_turn, sources=src,
                                   targets=plan["targets"], root=repo))
            row["source_pins"] = len(src)
        except (ValueError, OSError, KeyError, TypeError) as exc:
            row.update(disposition="UNVERIFIED", error_class=type(exc).__name__)
        rows.append(row)
    return {"schema": 1, "new_inference_calls": 0, "rows": rows}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: replay.py NEW_PRIVATE_RUN_ID")
    report = run()
    body = encoded(report)
    with directory(ROOT, sys.argv[1], create=True) as fd:
        WireDebug(fd).write_record("cohort-recovery.json", body)
    print(json.dumps({"sha256": digest(body), "runs": len(report["rows"]),
        "dispositions": collections.Counter(r["disposition"] for r in report["rows"]),
        "verified_turns": sum(r.get("turns_verified", 0) for r in report["rows"])}))
