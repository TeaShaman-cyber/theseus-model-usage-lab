"""Replay actual archived Kimi/MiMo finals against the pinned source snapshot.
No network or model calls. Semantic labels are independent human/experimental
adjudications, not inferred by the recovery implementation.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0, str(BASE.parents[1] / "deepseek-harness"))
from repository_review import read_manifest_sources, observed_reads
from repository_final import unwrap
from review_recovery import recover_run
from live import unique_fields

def sha(b):
    return hashlib.sha256(b).hexdigest()

def load(p):
    return json.loads(p.read_bytes(), object_pairs_hook=unique_fields)

def main(source_repo):
    adjudication = load(HERE / "adjudication.json")
    head = adjudication["head"]
    plans = {
        "Kimi": "20261205-nanogpt-dsh-kimi-pr259-original",
        "MiMo": "20261205-nanogpt-dsh-mimo-pr259-original",
    }
    archive = BASE / "raw-review-journal"
    manifest = {r["path"]: r for r in load(archive / "manifest.json")["files"]}
    needed = {}
    inputs = {}
    for model, folder in plans.items():
        planfile = BASE.parent / folder / "plan.json"
        plan = load(planfile)
        run = plan["run_id"]
        retained = BASE / "retained-review-journal" / run
        receipt = load(retained / "experiment-receipt.json")
        assert sha(planfile.read_bytes()) == receipt["plan_sha256"]
        assert plan["head"] == receipt["head"] == head
        assert sha((retained / "experiment-receipt.json").read_bytes()) == manifest[run+"/live/experiment-receipt.json"]["sha256"]
        inputs[model] = (run, plan, receipt, load(retained / "recovery.json"))
        for t in receipt["turns"]:
            for name in ("provider-request.json", "provider-response.sse", "wire-terminal.json"):
                needed[run+"/live/turns/"+t["id"]+"/"+name] = None
        needed[run+"/live/workspace.json"] = None
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        with subprocess.Popen(["zstd", "-dc", "--long=27", str(archive / "journal.tar.zst")], stdout=subprocess.PIPE) as proc:
            with tarfile.open(fileobj=proc.stdout, mode="r|") as tar:
                for m in tar:
                    if m.name not in needed:
                        continue
                    assert m.isfile() and needed[m.name] is None
                    b = tar.extractfile(m).read()
                    pin = manifest[m.name]
                    assert len(b) == pin["bytes"] and sha(b) == pin["sha256"]
                    f = tmp / sha(m.name.encode())
                    f.write_bytes(b)
                    needed[m.name] = f
            assert proc.wait() == 0
        assert all(needed.values())
        repo = tmp / "source"
        repo.mkdir()
        with subprocess.Popen(["git", "-C", source_repo, "archive", head], stdout=subprocess.PIPE) as proc:
            with tarfile.open(fileobj=proc.stdout, mode="r|") as tar:
                tar.extractall(repo, filter="data")
            assert proc.wait() == 0
        results = []
        for model, (run, plan, receipt, previous) in inputs.items():
            src = read_manifest_sources(repo, plan["source"])
            root = str(Path(load(needed[run+"/live/workspace.json"])["path"]) / "repo")
            def turn(tid):
                return tuple(needed[run+"/live/turns/"+tid+"/"+f].read_bytes() for f in (
                    "provider-request.json","provider-response.sse","wire-terminal.json"))
            recovered = recover_run(receipt, turn, sources=src, targets=plan["targets"], root=root)
            for k in ("disposition","final_sha256","original_final","selected_turn","review","diagnostic"):
                assert recovered[k] == previous[k], (model,k)
            assert recovered["semantic_adjudication"] == "PENDING" and recovered["review_complete"] is False
            candidate = json.loads(unwrap(recovered["original_final"]), object_pairs_hook=unique_fields)
            delivered = observed_reads(json.loads(turn(recovered["selected_turn"])[0])["messages"], src, root=root)
            rows = [r for r in adjudication["rows"] if r["model"] == model]
            assert len(rows) == len(candidate["findings"])
            for index, (finding, row) in enumerate(zip(candidate["findings"], rows, strict=True),1):
                path, line = finding["path"], finding["line"]
                assert (row["index"],row["path"],row["line"]) == (index,path,line)
                exact = finding["quote"].strip() == src[path].splitlines()[line-1].strip()
                assert exact == (row.get("citation") != "FAIL_ORIGINAL_SHORTENED_QUOTE")
                assert line in delivered[path]
                results.append({"model":model,"index":index,"original_final_sha256":recovered["final_sha256"],
                    "finding_sha256":sha(json.dumps(finding,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()),
                    "exact_citation":exact,"delivered":True,"semantic_label":row["disposition"]})
            assert read_manifest_sources(repo,plan["source"]) == src
        assert len(results)==9
        return {"source_head":head,"archive_files_verified":len(needed),"claims":results,"inference_calls":0,
                "semantic_labels_are_external":True}

if __name__=="__main__":
    print(json.dumps(main(sys.argv[1]),ensure_ascii=False,indent=2))
