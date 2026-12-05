"""Freeze fresh matched CRAP review packets with or without native artifact facts."""
import importlib.util
import json
from pathlib import Path
import ast

ROOT=Path(__file__).resolve().parent
PREV=ROOT.parent/"20261205-invariant-requirement-discovery"
DONOR=ROOT.parent/"20261205-producer-evidence"
spec=importlib.util.spec_from_file_location("previous",PREV/"prepare.py")
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous)
prior=previous.prior

def evidence_text(data):
    lines=["Observed native producer and report metadata for the reviewed code revision:",
           "GitHub CI used a merge checkout; relevant source trees and report/producer code match the reviewed head.",
           "Coverage configuration used:",data["coverage_ini"].rstrip(),
           "Grouped source and artifact observations. Tracked files are Python files under session_search/scripts and .mjs files under functions; LCOV counts distinct SF paths (JS paths relative to functions). Report files are distinct paths with at least one function row; report units count rows, not files. UNKNOWN counts rows with null CRAP. Counts describe the artifacts, not QA findings or whether a review issue is already known.",
           "language | directory | tracked files | LCOV files | report files | report units | unknown units"]
    for row in data["rows"]:
        lines.append(" | ".join(str(row[k]) for k in ("language","root","tracked_source_files","lcov_files","report_files","report_units","unknown_units")))
    return "\n".join(lines)

def build():
    schedule=[]
    for model in prior.PROFILES:
        order=prior.ORDER if model=="super" else tuple(reversed(prior.ORDER))
        for case,arm0 in order:
            arm="base" if arm0=="base" else "evidence"
            ident=f"{model}-crap-{case}-{arm}"
            old=PREV/"slots"/f"{model}-{case}-base"
            oldraw=(old/"plan.json").read_bytes()
            oldpin=prior.sha(oldraw)
            plan=json.loads(oldraw)
            req=plan["request"]
            source_prompt=req["wire"]["messages"][0]["content"]
            ev=json.loads((ROOT/f"evidence-{case}.json").read_text())
            assert ev["source_revision"]==plan["revision"]
            for path in ("qa/crap/run.sh","qa/crap/report.py"):
                assert ev["source_sha256"][path]==plan["file_sha256"][path]
            # Both prior arms deliberately use original README; never substitute later documentation.
            assert plan["file_sha256"]["qa/crap/README.md"]==json.loads((ROOT/"evidence-a.json").read_text())["source_sha256"]["qa/crap/README.md"]
            prompt=source_prompt if arm=="base" else source_prompt+"\n\n"+evidence_text(ev)
            req.update(id=ident,arm=arm,prompt_sha256=prior.sha(prompt.encode()))
            req["wire"]["messages"]=[{"role":"user","content":prompt}]
            req["wire_sha256"]=prior.sha(prior.compact(req["wire"]))
            assert req["source_sha256"]==json.loads(oldraw)["request"]["source_sha256"]
            new=dict(status="FROZEN_BEFORE_INFERENCE",request=req,family="crap",revision=plan["revision"],
                     file_sha256=plan["file_sha256"],prior_plan_sha256=oldpin,
                     evidence_sha256=prior.sha((ROOT/f"evidence-{case}.json").read_bytes()) if arm=="evidence" else None)
            raw=prior.dump(new);pin=prior.sha(raw.encode())
            slot=ROOT/"slots"/ident;slot.mkdir(parents=True)
            (slot/"plan.json").write_text(raw)
            template=(old/"probe.py").read_text();assert template.count(oldpin)==1
            template=template.replace(oldpin,pin);ast.parse(template)
            (slot/"probe.py").write_text(template)
            schedule.append(dict(id=ident,model=model,family="crap",case=case,arm=arm,plan_sha256=pin,wire_sha256=req["wire_sha256"]))
    assert len(schedule)==8
    (ROOT/"schedule.json").write_text(prior.dump(dict(status="FROZEN_BEFORE_INFERENCE",order=schedule,max_attempts=8,
        stop="No retries, stop on incomplete transport or nonzero reported cost, one in flight per model, no paid fallback.",
        limitation="Selected second historical family, two revisions, one sample per cell. Native CI observations are source-conditioned and do not supply a QA verdict. No later test contents, corrected README or historical review supplied.")))
    for f in ("verify.py","advance.py"):
        body=(DONOR/f).read_text().replace("mul-producer-","mul-coverage-")
        (ROOT/f).write_text(body)

if __name__=="__main__":build()
