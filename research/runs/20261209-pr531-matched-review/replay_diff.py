"""Replay frozen PR531, compare original and opt-in diff provenance; offline."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"deepseek-harness"))
from review_recovery import recover_run

def sha(b):
    return hashlib.sha256(b).hexdigest()

def main(repo):
    manifest=json.loads((HERE/"manifest.json").read_bytes())
    expected={x["path"]:x for x in manifest["files"]}
    assert len(expected)==len(manifest["files"])
    data={}
    with subprocess.Popen(["zstd","-dc","--long=27",str(HERE/"journal.tar.zst")],stdout=subprocess.PIPE) as proc:
        with tarfile.open(fileobj=proc.stdout,mode="r|") as tar:
            for m in tar:
                assert m.isfile() and m.name in expected and m.name not in data
                b=tar.extractfile(m).read()
                pin=expected[m.name]
                assert len(b)==pin["bytes"] and sha(b)==pin["sha256"]
                data[m.name]=b
        assert proc.wait()==0
    assert data.keys()==expected.keys()
    plan=json.loads(data["plan.json"])
    report=json.loads(data["phase1/result.json"])
    assert report["source_sha256"]==sha(data["plan.json"])
    assert plan["head"]=="3f416558f10f1b2322d7423e6b74fd1411550773"
    assert plan["base"]=="46c6d943248e340a17a0c5a7df16bcd23dc7ef92"
    def git(*args):
        return subprocess.check_output(["git","-C",repo,*args])
    sources={}
    for path,pin in plan["source"].items():
        if path=="review.diff":
            b=git("diff","--no-ext-diff","--no-textconv","--no-color",plan["base"],plan["head"],"--")
        else:
            b=git("show",plan["head"]+":"+path)
        assert len(b)==pin["bytes"] and sha(b)==pin["sha256"],path
        sources[path]=b.decode("utf-8")
    def load(tid):
        return tuple(data["phase1/turns/"+tid+"/"+name] for name in (
            "provider-request.json","provider-response.sse","wire-terminal.json"))
    receipt={"status":report["status"],"turns":report["turns"]}
    options=dict(sources=sources,targets=set(plan["targets"]),root=Path(plan["root"])/"repo")
    old=recover_run(receipt,load,**options)
    assert old==report["recovery"]
    new=recover_run(receipt,load,**options,diff_path="review.diff")
    assert old["disposition"]=="RECOVERED_TEXT_NEEDS_REPAIR"
    assert new["disposition"]=="RECOVERED_REVIEW"
    assert new["original_final"]==old["original_final"]
    assert new["final_sha256"]==old["final_sha256"]
    assert new["target_lines_observed"]==new["target_lines_total"]==1007
    assert new["direct_target_lines_observed"]==0 and new["diff_target_lines_observed"]==1007
    assert len(new["review"]["findings"])==5 and len(new["review"]["unresolved"])==6
    assert new["review"]["coverage"]=="PARTIAL"
    assert new["semantic_adjudication"]=="PENDING" and not new["review_complete"]
    return {"archive_files_verified":len(data),"source_pins_verified":len(sources),
            "original_receipt_sha256":sha(data["phase1/result.json"]),
            "original_disposition":old["disposition"],"original_result_reproduced":True,
            "recovered":new,"inference_calls":0}

if __name__=="__main__":
    print(json.dumps(main(sys.argv[1]),ensure_ascii=False,indent=2))
