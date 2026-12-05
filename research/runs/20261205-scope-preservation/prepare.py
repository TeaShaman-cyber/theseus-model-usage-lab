from pathlib import Path
import importlib.util
import json
import subprocess

ROOT = Path(__file__).resolve().parent
REPO = Path.home() / "work/theseus-session-search-lab"
PREV = ROOT.parent / "20261205-invariant-requirement-discovery"
PILOT = ROOT.parent / "20261204-review-invariant-pilot"
spec = importlib.util.spec_from_file_location("prior", PILOT / "prepare.py")
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)
REVS = {
    "pagination": {"a":"e7907962f9ce4754acf0f511f3a6ea7a6b5a5db1","b":"35d927ce747838e65f111a7a962c0aefb4c3a9c9"},
    "map": {"a":"6d7ba485cb8e6f773520c49874deabf044046bf0","b":"89824d1d3282cb3f7c7ad84502538f2b6f0c7dc0"},
}
GUIDE = ("\nReview invariant: trace the required domain across producer and consumer boundaries. "
         "Account for identity, filters, pagination, grouping and explicitly permitted exclusions; "
         "a summary or count is not proof of completeness. For a finding, identify a concrete valid "
         "missing, extra or misclassified item and its observable consequence. "
         "Do not report a violation solely because the invariant is relevant.")
BASELINE = prior.BASELINE.replace("supplied module","supplied project materials").replace(
    "stated contract and source","project documentation and source")

def source(rev, path):
    return subprocess.check_output(["git","-C",str(REPO),"show",rev+":"+path])

def packet(family, case):
    rev=REVS[family][case]
    if family=="pagination":
        files = {"docs/qa.md":source(REVS[family]["a"],"docs/qa.md"),
                 "tools/pr/codex-review-status.sh":source(rev,"tools/pr/codex-review-status.sh"),
                 "scripts/codex_review_status.py":source(rev,"scripts/codex_review_status.py")}
    else:
        path=".github/workflows/repository-map.yml"
        files={path:source(rev,path)}
        if case=="b":
            path="scripts/verify_repository_map.py"
            files[path]=source(rev,path)
    parts=["Project materials:"]
    for name,b in files.items():
        parts.append("File: "+name+"\n"+"\n".join(f"{i:04d} | {s}" for i,s in enumerate(b.decode().splitlines(),1)))
    return "\n\n".join(parts),{name:prior.sha(b) for name,b in files.items()}

def build():
    schedule=[]
    # Interleave families and reverse the original four-condition block for the other model.
    for model in prior.PROFILES:
        orders=[prior.ORDER,tuple(reversed(prior.ORDER))]
        if model=="lightning": orders.reverse()
        for i in range(4):
            families=("pagination","map") if model=="super" else ("map","pagination")
            for family in families:
                case,arm=orders[0 if family=="pagination" else 1][i]
                ident=f"{model}-{family}-{case}-{arm}"
                old=PREV/"slots"/f"{model}-{case}-{arm}"
                oldraw=(old/"plan.json").read_bytes()
                oldpin=prior.sha(oldraw)
                template=(old/"probe.py").read_text()
                assert template.count(oldpin)==1
                materials,hashes=packet(family,case)
                prompt=BASELINE+"\n\n"+materials+(GUIDE if arm=="rule" else "")
                wire=json.loads(oldraw)["request"]["wire"]
                wire["messages"]=[{"role":"user","content":prompt}]
                req=dict(id=ident,case=case,arm=arm,profile=model,source_sha256=prior.sha(materials.encode()),
                         prompt_sha256=prior.sha(prompt.encode()),wire_sha256=prior.sha(prior.compact(wire)),wire=wire)
                plan=dict(status="FROZEN_BEFORE_INFERENCE",request=req,family=family,
                          revision=REVS[family][case],file_sha256=hashes,prior_plan_sha256=oldpin)
                raw=prior.dump(plan)
                pin=prior.sha(raw.encode())
                slot=ROOT/"slots"/ident
                slot.mkdir(parents=True)
                (slot/"plan.json").write_text(raw)
                (slot/"probe.py").write_text(template.replace(oldpin,pin))
                schedule.append(dict(id=ident,model=model,family=family,case=case,arm=arm,plan_sha256=pin,wire_sha256=req["wire_sha256"]))
    assert len(schedule)==16 and len({s["id"] for s in schedule})==16
    (ROOT/"schedule.json").write_text(prior.dump(dict(status="FROZEN_BEFORE_INFERENCE",order=schedule,max_attempts=16,
        stop="No retries; stop new admission on incomplete transport; one in flight per model; no paid fallback.",
        evaluator_evidence_sha256=prior.sha((ROOT/"evidence.json").read_bytes()),
        limitation="Two selected historical families from one repository; distinct mechanisms, not independent repositories. No evaluator fixtures or later regression tests supplied.")))

if __name__=="__main__":
    build()
