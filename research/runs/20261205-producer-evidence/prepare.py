"""Freeze fresh matched map review packets with or without neutral producer facts."""
import importlib.util
import json
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parent
PREV=ROOT.parent/"20261205-scope-preservation"
spec=importlib.util.spec_from_file_location("previous",PREV/"prepare.py")
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous)
prior=previous.prior

def evidence_text(data):
    lines=["Observed producer metadata, generated from the same Git revision:",
           f"dekko {data['generator_version']}; map.json schema {data['schema_version']}; map.json rows {data['map_rows']}; parsed rows {data['parsed_rows']}; detail Markdown pages {data['detail_page_count']}.",
           "All literal slash-separated paths in the supplied source that exist in the Git tree, sorted lexically. Git mode/type is from ls-tree; map rows match exact file path or directory subtree; parsed rows have error=null. Root and detail columns denote raw literal substring presence, not a QA verdict.",
           "path | git mode/type | map rows | parsed rows | root MAP.md | detail pages"]
    for row in data["rows"]:
        lines.append(" | ".join([row["literal"],row["git_type"],str(row["map_rows"]),str(row["parsed_rows"]),
                                "present" if row["root_literal"] else "absent",", ".join(row["detail_pages"]) or "-"]))
    return "\n".join(lines)

def build():
    schedule=[]
    for model in prior.PROFILES:
        order=prior.ORDER if model=="super" else tuple(reversed(prior.ORDER))
        for case,arm0 in order:
            arm="base" if arm0=="base" else "evidence"
            ident=f"{model}-map-{case}-{arm}"
            old=PREV/"slots"/f"{model}-map-{case}-base"
            oldraw=(old/"plan.json").read_bytes()
            oldpin=prior.sha(oldraw)
            plan=json.loads(oldraw)
            req=plan["request"]
            source_prompt=req["wire"]["messages"][0]["content"]
            ev=json.loads((ROOT/f"evidence-{case}.json").read_text())
            assert ev["source_revision"]==plan["revision"]
            assert ev["source_sha256"]==plan["file_sha256"]
            prompt=source_prompt if arm=="base" else source_prompt+"\n\n"+evidence_text(ev)
            req.update(id=ident,arm=arm,prompt_sha256=prior.sha(prompt.encode()))
            req["wire"]["messages"]=[{"role":"user","content":prompt}]
            req["wire_sha256"]=prior.sha(prior.compact(req["wire"]))
            assert req["source_sha256"]==json.loads(oldraw)["request"]["source_sha256"]
            new=dict(status="FROZEN_BEFORE_INFERENCE",request=req,family="map",revision=plan["revision"],
                     file_sha256=plan["file_sha256"],prior_plan_sha256=oldpin,
                     evidence_sha256=prior.sha((ROOT/f"evidence-{case}.json").read_bytes()) if arm=="evidence" else None)
            raw=prior.dump(new);pin=prior.sha(raw.encode())
            slot=ROOT/"slots"/ident;slot.mkdir(parents=True)
            (slot/"plan.json").write_text(raw)
            template=(old/"probe.py").read_text();assert template.count(oldpin)==1
            (slot/"probe.py").write_text(template.replace(oldpin,pin))
            schedule.append(dict(id=ident,model=model,family="map",case=case,arm=arm,plan_sha256=pin,wire_sha256=req["wire_sha256"]))
    assert len(schedule)==8
    (ROOT/"schedule.json").write_text(prior.dump(dict(status="FROZEN_BEFORE_INFERENCE",order=schedule,max_attempts=8,
        stop="No retries, stop on incomplete transport or nonzero reported cost, one in flight per model, no paid fallback.",
        limitation="One selected historical family, two revisions, one sample per cell. Evidence is generic lexical path selection and measured producer metadata, not a gold finding. No later test content, evaluator results or semantic rule.")))
    for f in ("verify.py","advance.py"):
        body=(PREV/f).read_text().replace("mul-scope-","mul-producer-")
        (ROOT/f).write_text(body)

if __name__=="__main__":build()
