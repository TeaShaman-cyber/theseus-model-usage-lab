"""Offline A/B/C replay of already captured public PR evidence; no inference."""

import collections
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
PLAN_ROOT = Path(__file__).resolve().parents[1]
EVIDENCE_ROOT = Path.home() / ".local/share/theseus-reviewer-live"
WORKSPACE_ROOT = Path("/var/tmp")
WORKSPACE_PREFIX = "dsh-retained-review-"
STASH_REPLAY_PARENT = Path.home() / ".cache/theseus-stash-replay"
STASH_REPLAY_ROOT = None
STASH_REPLAY_ROOT_ENV = "THESEUS_STASH_REPLAY_ROOT"

# Exact binaries and library used for the retained 2026-12-06 comparison.
NODE_BINARY_SHA256 = "89af8424dd53e560b1933f87ba650d8bf57c83ca5a04600eefb31f416aabbae7"
DSH_PRUNER_LIBRARY_SHA256 = (
    "e86442e9a2403c392482b9035916e5610c251d62f3581892866404d69c064254"
)
STASH_BINARY_SHA256 = "e1a0074129d63c6139418ec65dc77c98299aa9b49a4db5c31eca3fc45586e7b7"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode()


def _trusted_root(path, code):
    candidate = Path(path)
    if candidate.is_symlink():
        raise ValueError(f"{code}_symlink")
    try:
        resolved = candidate.resolve(strict=True)
    except OSError as exc:
        raise ValueError(f"{code}_unavailable") from exc
    if not resolved.is_dir():
        raise ValueError(f"{code}_not_directory")
    return resolved


def _path_under(root, path, *, code, kind, private=False):
    root_path = _trusted_root(root, f"{code}_root")
    candidate = Path(path)
    if not candidate.is_absolute():
        candidate = root_path / candidate
    try:
        relative = candidate.relative_to(root_path)
    except ValueError as exc:
        raise ValueError(f"{code}_outside_allowed_root") from exc
    if not relative.parts or any(part in ("", ".", "..") for part in relative.parts):
        raise ValueError(f"{code}_outside_allowed_root")

    current = root_path
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            raise ValueError(f"{code}_symlink")
    try:
        resolved = candidate.resolve(strict=True)
    except OSError as exc:
        raise ValueError(f"{code}_unavailable") from exc
    if not resolved.is_relative_to(root_path):
        raise ValueError(f"{code}_outside_allowed_root")
    if kind == "file" and not resolved.is_file():
        raise ValueError(f"{code}_not_file")
    if kind == "dir" and not resolved.is_dir():
        raise ValueError(f"{code}_not_directory")
    if private:
        metadata = resolved.stat()
        if metadata.st_uid != os.geteuid() or stat.S_IMODE(metadata.st_mode) & 0o077:
            raise ValueError(f"{code}_not_private")
    return resolved


def _private_directory(path, code):
    candidate = Path(path)
    if candidate.is_symlink():
        raise ValueError(f"{code}_symlink")
    try:
        resolved = candidate.resolve(strict=True)
    except OSError as exc:
        raise ValueError(f"{code}_unavailable") from exc
    if not resolved.is_dir():
        raise ValueError(f"{code}_not_directory")
    metadata = resolved.stat()
    if metadata.st_uid != os.geteuid() or stat.S_IMODE(metadata.st_mode) & 0o077:
        raise ValueError(f"{code}_not_private")
    return resolved


def _private_named_directory(path, parent, prefix, code):
    parent_path = _trusted_root(parent, f"{code}_root")
    resolved = _path_under(parent_path, path, code=code, kind="dir", private=True)
    if resolved.parent != parent_path or not resolved.name.startswith(prefix):
        raise ValueError(f"{code}_outside_allowed_root")
    return resolved


def _pinned_file(path, expected_sha256, mismatch_code):
    candidate = Path(path)
    if candidate.is_symlink():
        raise ValueError(f"{mismatch_code}_symlink")
    try:
        resolved = candidate.resolve(strict=True)
        if not resolved.is_file():
            raise ValueError(f"{mismatch_code}_not_file")
        actual = digest(resolved.read_bytes())
    except OSError as exc:
        raise ValueError(f"{mismatch_code}_unavailable") from exc
    if actual != expected_sha256:
        raise ValueError(mismatch_code)
    return resolved


def _read_json(path, code):
    try:
        value = json.loads(Path(path).read_bytes())
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"{code}_invalid") from exc
    if not isinstance(value, dict):
        raise TypeError(f"{code}_invalid")
    return value


def _relative_snapshot_file(root, relative, code):
    if not isinstance(relative, str) or not relative or "\\" in relative:
        raise ValueError(f"{code}_outside_workspace")
    path = Path(relative)
    if path.is_absolute() or any(
        part in ("", ".", "..", ".git") for part in path.parts
    ):
        raise ValueError(f"{code}_outside_workspace")
    return _path_under(root, Path(root) / path, code=code, kind="file")


def fixture(path):
    configured_root = os.environ.get(STASH_REPLAY_ROOT_ENV) or STASH_REPLAY_ROOT
    if configured_root is None:
        raise ValueError("fixture_root_missing")
    root = _private_directory(configured_root, "fixture_root")
    fixture_path = _path_under(root, path, code="fixture_path", kind="file")
    records = json.loads(fixture_path.read_bytes())
    if not isinstance(records, dict) or any(
        not isinstance(key, str) or not isinstance(value, str)
        for key, value in records.items()
    ):
        raise ValueError("fixture_records_invalid")

    for line in sys.stdin:
        req = json.loads(line)
        if not isinstance(req, dict) or "id" not in req:
            continue
        method = req.get("method")
        error = None
        result = {}
        if method == "initialize":
            result = {
                "protocolVersion": req["params"]["protocolVersion"],
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "public-result-replay", "version": "1"},
            }
        elif method == "tools/list":
            result = {
                "tools": [
                    {
                        "name": "result",
                        "description": "Read one immutable fixture result",
                        "inputSchema": {
                            "type": "object",
                            "properties": {"id": {"type": "string"}},
                            "required": ["id"],
                            "additionalProperties": False,
                        },
                    }
                ]
            }
        elif method == "tools/call":
            args = req["params"].get("arguments", {})
            if (
                req["params"]["name"] != "result"
                or not isinstance(args, dict)
                or set(args) != {"id"}
                or args["id"] not in records
            ):
                error = {"code": -32602, "message": "Unknown fixture result"}
            else:
                result = {"content": [{"type": "text", "text": records[args["id"]]}]}
        elif method == "ping":
            result = {}
        else:
            error = {"code": -32601, "message": "Method not found"}
        reply = {"jsonrpc": "2.0", "id": req["id"]}
        reply["error" if error else "result"] = error or result
        print(json.dumps(reply), flush=True)


def native_pruner(records, node, library):
    node_path = _pinned_file(node, NODE_BINARY_SHA256, "node_binary_sha256_mismatch")
    library_path = _pinned_file(
        library, DSH_PRUNER_LIBRARY_SHA256, "dsh_library_sha256_mismatch"
    )
    js = """import fs from 'node:fs';
const {ToolResultPruner,resolveConfig}=await import(process.argv[1]);
const p=Object.create(ToolResultPruner.prototype);p.config=resolveConfig();
const records=JSON.parse(fs.readFileSync(0,'utf8'));
if(p.pruneContent([{type:'text',text:'short'}])!==null)throw Error('short changed');
if(p.pruneContent([{type:'text',text:'x'.repeat(9000)}])[0].text.length!==5159)throw Error('unexpected defaults');
const out={};for(const [id,text] of Object.entries(records)){
const blocks=p.pruneContent([{type:'text',text}]);out[id]=blocks===null?text:blocks[0].text;}
process.stdout.write(JSON.stringify(out));"""
    result = json.loads(
        subprocess.check_output(
            [str(node_path), "--input-type=module", "-e", js, str(library_path)],
            input=encode(records),
            timeout=20,
        )
    )
    if not isinstance(result, dict) or set(result) != set(records):
        raise ValueError("native_pruner_result_set_mismatch")
    if any(not isinstance(value, str) for value in result.values()):
        raise ValueError("native_pruner_result_invalid")
    return result


def stash_previews(records, binary):
    binary_path = _pinned_file(
        binary, STASH_BINARY_SHA256, "stash_binary_sha256_mismatch"
    )
    STASH_REPLAY_PARENT.mkdir(parents=True, mode=0o700, exist_ok=True)
    replay_parent = _private_directory(STASH_REPLAY_PARENT, "stash_replay_parent")
    with tempfile.TemporaryDirectory(prefix="stash-replay-", dir=replay_parent) as td:
        root = Path(td)
        _private_directory(root, "stash_replay_root")
        (root / "home").mkdir(mode=0o700)
        (root / "records.json").write_bytes(encode(records))
        # A fixed read-only local source, no attach, remote sources or writeback.
        (root / "stash.toml").write_text(
            f'mount_point = "{root}/mount"\ncache_max_bytes = 10000000\n'
            '[sources.replay]\nkind = "mcp"\ncommand = "/usr/bin/python3"\n'
            f'args = ["-B", "{Path(__file__).resolve()}", "--fixture", "{root}/records.json"]\n'
            f'env = {{ {STASH_REPLAY_ROOT_ENV} = {{ from_env = "{STASH_REPLAY_ROOT_ENV}" }} }}\n'
        )
        env = {
            "PATH": "/usr/bin:/bin",
            "HOME": str(root / "home"),
            "STASH_DATA_ROOT": str(root / "state"),
            STASH_REPLAY_ROOT_ENV: str(root),
            "DO_NOT_TRACK": "1",
            "CI": "true",
        }

        def cmd(*args):
            return subprocess.check_output(
                [str(binary_path), *args], env=env, timeout=30
            )

        previews, stored = {}, {}
        started = time.monotonic()
        try:
            cmd("create", "replay", "--config", str(root / "stash.toml"))
            for _ in range(12):
                if b"state: ready" in cmd("status", "replay"):
                    break
                time.sleep(1)
            else:
                raise RuntimeError("Stash mount not ready")
            if b"off" not in cmd("usage-analytics", "status"):
                raise RuntimeError("Stash usage analytics was not disabled")
            for key, value in records.items():
                out = cmd(
                    "tool",
                    "call",
                    "replay",
                    "replay/result",
                    "--input",
                    json.dumps({"id": key}),
                ).decode()
                metadata_files = list((root / "mount").rglob("call_metadata.json"))
                matches = [
                    item
                    for item in metadata_files
                    if json.loads(item.read_bytes()).get("input") == {"id": key}
                ]
                if len(matches) != 1:
                    raise RuntimeError("Stash result metadata cardinality mismatch")
                metadata = matches[0]
                data = (metadata.parent / "content/1.txt").read_bytes()
                if data != value.encode():
                    raise RuntimeError("Stash full result changed")
                previews[key] = out
                stored[key] = digest(data)
            return previews, stored, time.monotonic() - started
        finally:
            cmd("daemon", "stop")


def _load_inputs(evidence, planfile):
    evidence_path = _path_under(
        EVIDENCE_ROOT, evidence, code="evidence_path", kind="dir", private=True
    )
    plan_path = _path_under(PLAN_ROOT, planfile, code="plan_path", kind="file")
    receipt_path = _path_under(
        evidence_path,
        evidence_path / "experiment-receipt.json",
        code="receipt_path",
        kind="file",
    )
    plan_bytes = plan_path.read_bytes()
    receipt = _read_json(receipt_path, "experiment_receipt")
    plan = _read_json(plan_path, "plan")
    if receipt.get("status") != "COMPLETED":
        raise ValueError("experiment_not_completed")
    if receipt.get("plan_sha256") != digest(plan_bytes):
        raise ValueError("plan_sha256_mismatch")
    return evidence_path, receipt_path, receipt, plan


def _load_workspace(evidence, plan):
    workspace_record = _read_json(
        _path_under(
            evidence,
            evidence / "workspace.json",
            code="workspace_receipt_path",
            kind="file",
        ),
        "workspace_receipt",
    )
    workspace_value = workspace_record.get("path")
    if not isinstance(workspace_value, str):
        raise TypeError("workspace_path_invalid")
    workspace = _private_named_directory(
        workspace_value, WORKSPACE_ROOT, WORKSPACE_PREFIX, "workspace_path"
    )
    repo = _path_under(workspace, workspace / "repo", code="snapshot_repo", kind="dir")
    source_entries = plan.get("source")
    if not isinstance(source_entries, dict):
        raise TypeError("plan_source_manifest_invalid")
    sources = {}
    for relative, metadata in source_entries.items():
        source_path = _relative_snapshot_file(repo, relative, "source_path")
        if not isinstance(metadata, dict) or not isinstance(
            metadata.get("sha256"), str
        ):
            raise TypeError("source_manifest_entry_invalid")
        data = source_path.read_bytes()
        if digest(data) != metadata["sha256"]:
            raise ValueError("source_sha256_mismatch")
        try:
            sources[relative] = data.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError("source_not_utf8") from exc
    targets = plan.get("targets")
    if not isinstance(targets, list) or any(
        not isinstance(path, str) or path not in sources for path in targets
    ):
        raise ValueError("plan_targets_outside_source_manifest")
    return repo, sources, targets


def _load_histories(evidence, receipt):
    turns = receipt.get("turns")
    if not isinstance(turns, list):
        raise TypeError("experiment_turns_invalid")
    turns_root = _path_under(
        evidence, evidence / "turns", code="turns_path", kind="dir", private=True
    )
    messages, records, denied = [], {}, set()
    for turn in turns:
        turn_id = turn.get("id") if isinstance(turn, dict) else None
        if (
            not isinstance(turn_id, str)
            or not re.fullmatch(r"[A-Za-z0-9._-]{1,128}", turn_id)
            or turn_id in (".", "..")
        ):
            raise ValueError("turn_id_invalid")
        directory = _path_under(
            turns_root,
            turns_root / turn_id,
            code="turn_path",
            kind="dir",
            private=True,
        )
        request_path = _path_under(
            directory,
            directory / "provider-request.json",
            code="provider_request_path",
            kind="file",
        )
        raw = request_path.read_bytes()
        if digest(raw) != turn.get("request_sha256"):
            raise ValueError("provider_request_sha256_mismatch")
        request = _read_json(request_path, "provider_request")
        history = request.get("messages")
        if not isinstance(history, list):
            raise TypeError("provider_request_messages_invalid")
        messages.append(history)

        projection_path = directory / "scope-projection.json"
        if projection_path.exists() or projection_path.is_symlink():
            projection_path = _path_under(
                directory,
                projection_path,
                code="scope_projection_path",
                kind="file",
            )
            projection = _read_json(projection_path, "scope_projection")
            denials = projection.get("denials")
            if not isinstance(denials, list):
                raise ValueError("scope_denials_invalid")
            for denial in denials:
                if not isinstance(denial, dict) or not isinstance(
                    denial.get("id"), str
                ):
                    raise TypeError("scope_denial_invalid")
                denied.add(denial["id"])

        for message in history:
            if not isinstance(message, dict):
                raise TypeError("provider_request_message_invalid")
            if message.get("role") != "tool":
                continue
            key, value = message.get("tool_call_id"), message.get("content")
            if not isinstance(key, str) or not isinstance(value, str):
                raise TypeError("tool_result_invalid")
            if key in records and records[key] != value:
                raise ValueError("tool_result_conflict")
            records[key] = value
    return messages, records, denied


def _measure(messages, replacement, sources, root, targets, findings, observed_reads):
    totals = collections.Counter()
    coverage = {}
    final_wire = []
    for history in messages:
        wire = [
            {**message, "content": replacement[message["tool_call_id"]]}
            if message.get("role") == "tool"
            and message.get("tool_call_id") in replacement
            else message
            for message in history
        ]
        final_wire = wire
        for message in wire:
            totals[message.get("role", "unknown")] += len(encode(message))
        for path, lines in observed_reads(wire, sources, root=root).items():
            coverage.setdefault(path, set()).update(lines)
    last = observed_reads(final_wire, sources, root=root)
    return {
        "message_bytes": sum(totals.values()),
        "tool_bytes": totals["tool"],
        "final_message_bytes": sum(len(encode(message)) for message in final_wire),
        "target_lines": sum(len(coverage.get(path, set())) for path in targets),
        "final_target_lines": sum(len(last.get(path, set())) for path in targets),
        "final_finding_anchors": sum(
            finding["line"] in last.get(finding["path"], set()) for finding in findings
        ),
    }


def main(evidence, planfile, node, library, stash):
    sys.path.insert(0, str(REPO_ROOT / "research" / "deepseek-harness"))
    from repository_review import observed_reads

    evidence_path, receipt_path, receipt, plan = _load_inputs(evidence, planfile)
    root, sources, targets = _load_workspace(evidence_path, plan)
    messages, records, denied = _load_histories(evidence_path, receipt)
    review = receipt.get("review", {})
    if not isinstance(review, dict):
        raise TypeError("review_record_invalid")
    findings = review.get("findings", [])
    if not isinstance(findings, list):
        raise TypeError("review_findings_invalid")
    if any(
        not isinstance(finding, dict)
        or finding.get("path") not in sources
        or not isinstance(finding.get("line"), int)
        for finding in findings
    ):
        raise ValueError("review_finding_anchor_invalid")

    eligible = {key: value for key, value in records.items() if key not in denied}
    pruned = native_pruner(eligible, node, library)
    previews, hashes, seconds = stash_previews(eligible, Path(stash))
    if set(hashes) != set(eligible) or set(previews) != set(eligible):
        raise ValueError("stash_full_result_set_mismatch")

    result = {
        "source_receipt_sha256": digest(receipt_path.read_bytes()),
        "turns": len(messages),
        "unique_tool_results": len(records),
        "unchanged_denials": len(denied),
        "target_total": sum(len(sources[path].splitlines()) for path in targets),
        "A": _measure(messages, {}, sources, root, targets, findings, observed_reads),
        "B": _measure(
            messages, pruned, sources, root, targets, findings, observed_reads
        ),
        "C": _measure(
            messages, previews, sources, root, targets, findings, observed_reads
        ),
        "B_changed": sum(pruned[key] != value for key, value in eligible.items()),
        "C_full_results_verified": len(hashes),
        "C_preview_seconds": seconds,
        "results": [
            {
                "id": key,
                "original_bytes": len(value.encode()),
                "pruned_bytes": len(pruned[key].encode()),
                "stash_preview_bytes": len(previews[key].encode()),
                "sha256": hashes[key],
            }
            for key, value in eligible.items()
        ],
    }
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--fixture":
        fixture(sys.argv[2])
    elif len(sys.argv) == 6:
        main(*sys.argv[1:])
    else:
        raise SystemExit(
            "usage: compare.py EVIDENCE_DIR PLAN_FILE NODE_BINARY DSH_PRUNER_LIBRARY STASH_BINARY"
        )
