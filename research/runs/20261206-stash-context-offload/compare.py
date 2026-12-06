"""Offline A/B/C replay of already captured public PR evidence; no inference."""
import collections
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

def digest(data):
    return hashlib.sha256(data).hexdigest()

def encode(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode()

def fixture(path):
    records = json.loads(Path(path).read_bytes())
    for line in sys.stdin:
        req = json.loads(line)
        if "id" not in req:
            continue
        method = req["method"]
        error = None
        if method == "initialize":
            result = {"protocolVersion": req["params"]["protocolVersion"],
                      "capabilities": {"tools": {}},
                      "serverInfo": {"name": "public-result-replay", "version": "1"}}
        elif method == "tools/list":
            result = {"tools": [{"name": "result", "description": "Read one immutable fixture result",
                "inputSchema": {"type": "object", "properties": {"id": {"type": "string"}},
                                "required": ["id"], "additionalProperties": False}}]}
        elif method == "tools/call":
            args = req["params"].get("arguments", {})
            if req["params"]["name"] != "result" or set(args) != {"id"} or args["id"] not in records:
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
    # Execute actual pinned DSH pure method; not a reimplementation of pruning.
    js = """import fs from 'node:fs';
const {ToolResultPruner,resolveConfig}=await import(process.argv[1]);
const p=Object.create(ToolResultPruner.prototype);p.config=resolveConfig();
const records=JSON.parse(fs.readFileSync(0,'utf8'));
if(p.pruneContent([{type:'text',text:'short'}])!==null)throw Error('short changed');
if(p.pruneContent([{type:'text',text:'x'.repeat(9000)}])[0].text.length!==5159)throw Error('unexpected defaults');
const out={};for(const [id,text] of Object.entries(records)){
const blocks=p.pruneContent([{type:'text',text}]);out[id]=blocks===null?text:blocks[0].text;}
process.stdout.write(JSON.stringify(out));"""
    return json.loads(subprocess.check_output(
        [node, "--input-type=module", "-e", js, str(library)],
        input=encode(records), timeout=20))

def stash_previews(records, binary):
    with tempfile.TemporaryDirectory(prefix="stash-replay-", dir="/var/tmp") as td:
        root = Path(td)
        (root/"home").mkdir(mode=0o700)
        (root/"records.json").write_bytes(encode(records))
        # A fixed read-only local source, no attach, remote sources or writeback.
        (root/"stash.toml").write_text(
            f'mount_point = "{root}/mount"\ncache_max_bytes = 10000000\n'
            '[sources.replay]\nkind = "mcp"\ncommand = "/usr/bin/python3"\n'
            f'args = ["-B", "{Path(__file__).resolve()}", "--fixture", "{root}/records.json"]\n')
        env = {"PATH": "/usr/bin:/bin", "HOME": str(root/"home"),
               "STASH_DATA_ROOT": str(root/"state"), "DO_NOT_TRACK": "1", "CI": "true"}
        def cmd(*args):
            return subprocess.check_output([str(binary), *args], env=env, timeout=30)
        previews, stored = {}, {}
        started = time.monotonic()
        try:
            cmd("create", "replay", "--config", str(root/"stash.toml"))
            for _ in range(12):
                if b"state: ready" in cmd("status", "replay"):
                    break
                time.sleep(1)
            else:
                raise RuntimeError("Stash mount not ready")
            assert b"off" in cmd("usage-analytics", "status")
            for key, value in records.items():
                out = cmd("tool", "call", "replay", "replay/result",
                          "--input", json.dumps({"id": key})).decode()
                metas = [f for f in (root/"mount").rglob("call_metadata.json")
                         if json.loads(f.read_bytes())["input"] == {"id": key}]
                meta, = metas
                data = (meta.parent/"content/1.txt").read_bytes()
                assert data == value.encode(), "full result changed"
                previews[key] = out
                stored[key] = digest(data)
            return previews, stored, time.monotonic()-started
        finally:
            cmd("daemon", "stop")

def main(evidence, planfile, node, library, stash):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"deepseek-harness"))
    from repository_review import observed_reads
    evidence, planfile = Path(evidence), Path(planfile)
    receipt = json.loads((evidence/"experiment-receipt.json").read_bytes())
    plan = json.loads(planfile.read_bytes())
    assert receipt["status"] == "COMPLETED"
    root = Path(json.loads((evidence/"workspace.json").read_bytes())["path"])/"repo"
    sources = {f: (root/f).read_text() for f in plan["source"]}
    assert all(digest((root/f).read_bytes()) == v["sha256"] for f,v in plan["source"].items())
    messages, records, denied = [], {}, set()
    for turn in receipt["turns"]:
        directory = evidence/"turns"/turn["id"]
        raw = (directory/"provider-request.json").read_bytes()
        assert digest(raw) == turn["request_sha256"]
        messages.append(json.loads(raw)["messages"])
        proj = directory/"scope-projection.json"
        if proj.exists():
            denied.update(d["id"] for d in json.loads(proj.read_bytes())["denials"])
        for msg in messages[-1]:
            if msg["role"] == "tool":
                key, val = msg["tool_call_id"], msg["content"]
                assert isinstance(val, str)
                assert records.setdefault(key, val) == val
    eligible = {k: v for k,v in records.items() if k not in denied}
    pruned = native_pruner(eligible, node, library)
    previews, hashes, seconds = stash_previews(eligible, Path(stash))
    assert set(hashes) == set(eligible)
    def measure(replacement):
        totals = collections.Counter()
        coverage = {}
        for history in messages:
            wire = [{**m, "content": replacement[m["tool_call_id"]]}
                    if m["role"]=="tool" and m["tool_call_id"] in replacement else m
                    for m in history]
            for m in wire:
                totals[m["role"]] += len(encode(m))
            for path, lines in observed_reads(wire,sources,root=root).items():
                coverage.setdefault(path,set()).update(lines)
        last = observed_reads(wire,sources,root=root)
        return {"message_bytes": sum(totals.values()), "tool_bytes": totals["tool"],
                "final_message_bytes": sum(len(encode(m)) for m in wire),
                "target_lines":sum(len(coverage.get(p,set())) for p in plan["targets"]),
                "final_target_lines":sum(len(last.get(p,set())) for p in plan["targets"]),
                "final_finding_anchors":sum(f["line"] in last.get(f["path"],set()) for f in receipt["review"]["findings"])}
    print(json.dumps({"source_receipt_sha256":digest((evidence/"experiment-receipt.json").read_bytes()),
        "turns":len(messages),"unique_tool_results":len(records),"unchanged_denials":len(denied),
        "target_total":sum(len(sources[p].splitlines()) for p in plan["targets"]),
        "A":measure({}),"B":measure(pruned),"C":measure(previews),
        "B_changed":sum(pruned[k]!=v for k,v in eligible.items()),
        "C_full_results_verified":len(hashes),"C_preview_seconds":seconds,
        "results":[{"id":k,"original_bytes":len(v.encode()),"pruned_bytes":len(pruned[k].encode()),
                    "stash_preview_bytes":len(previews[k].encode()),"sha256":hashes[k]}
                   for k,v in eligible.items()]},indent=2,sort_keys=True))

if __name__ == "__main__":
    if sys.argv[1] == "--fixture":
        fixture(sys.argv[2])
    else:
        main(*sys.argv[1:])
