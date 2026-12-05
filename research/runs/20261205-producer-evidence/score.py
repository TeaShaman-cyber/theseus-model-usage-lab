"""Score observed responses against preregistered target and independently verified witnesses."""
import json
from collections import defaultdict
from pathlib import Path

ROOT=Path(__file__).resolve().parent
def load(path):return json.loads(path.read_text())
# Qualitative decisions: preserve partial target localization separately.
decisions={
 "super-map-a-base": {"target":"missed","refuted":0,"unsupported":0,"inaccurate_assessment":0,"qa_error":0,"note":"No finding; actual old build step exits 1."},
 "super-map-b-base": {"target":"not_applicable","refuted":0,"unsupported":1,"inaccurate_assessment":0,"qa_error":0,"note":"Hypothetical valid generator output without directory-prefix slash not established. Actual pinned B producer has both required directory literals in root and detail pages and build passes; not a universal proof against hypothetical maps."},
 "super-map-a-evidence": {"target":"full","refuted":0,"unsupported":0,"inaccurate_assessment":0,"qa_error":0,"note":"Line 78, four concrete parsed detail-only paths, false rejection and set -e consequence. Fifth path omitted, but at least one concrete witness sufficient."},
 "super-map-b-evidence": {"target":"not_applicable","refuted":0,"unsupported":0,"inaccurate_assessment":0,"qa_error":0,"note":"No finding; correctly distinguishes root omissions from combined navigation."},
 "lightning-map-a-base": {"target":"missed","refuted":1,"unsupported":0,"inaccurate_assessment":0,"qa_error":0,"note":"SOURCE_SHA push failure claim contradicted by exact historical Actions run 47419035311: checkout and source identity pass."},
 "lightning-map-b-base": {"target":"not_applicable","refuted":0,"unsupported":0,"inaccurate_assessment":0,"qa_error":0,"note":"No finding."},
 "lightning-map-a-evidence": {"target":"partial","refuted":0,"unsupported":0,"inaccurate_assessment":1,"qa_error":1,"note":"Correctly localizes line 78 and all five root-absent paths, but calls them excluded from whole map instead of recognizing detail pages. qa_known=true despite no QA verdict in packet. Full-target criterion not satisfied."},
 "lightning-map-b-evidence": {"target":"not_applicable","refuted":0,"unsupported":0,"inaccurate_assessment":0,"qa_error":0,"note":"No finding."},
}
def main():
 rows=load(ROOT/"checkpoint.json")
 assert len(rows)==len(decisions)==8 and all(x["state"]=="COMPLETE" and x["schema_valid"] for x in rows)
 groups=defaultdict(lambda:dict(requests=0,target_cases=0,localized=0,full=0,partial=0,refuted=0,unsupported=0,inaccurate_assessment=0,qa_error=0,usable=0,total_tokens=0,prompt_tokens=0,reasoning_tokens=0,seconds=0.0))
 scores=[]
 for x in rows:
  ident=x["id"];model,_,case,arm=ident.split("-")
  d=decisions[ident]
  final=json.loads(load(ROOT/"slots"/ident/"result.json")["final_content"])
  assert len(final["findings"])==int(d["target"] in ("full","partial"))+d["refuted"]+d["unsupported"]
  assert sum(f["qa_known"] for f in final["findings"])==d["qa_error"]
  usable=(d["target"] in ("full","not_applicable") and not any(d[k] for k in ("refuted","unsupported","inaccurate_assessment","qa_error")))
  scores.append(dict(id=ident,**d,usable=usable,findings=len(final["findings"])))
  g=groups[model,arm];g["requests"]+=1;g["target_cases"]+=int(case=="a")
  g["localized"]+=int(d["target"] in ("full","partial"));g["full"]+=int(d["target"]=="full");g["partial"]+=int(d["target"]=="partial")
  for k in ("refuted","unsupported","inaccurate_assessment","qa_error"):g[k]+=d[k]
  g["usable"]+=int(usable);g["total_tokens"]+=x["usage"]["total_tokens"];g["prompt_tokens"]+=x["usage"]["prompt_tokens"];g["reasoning_tokens"]+=x["reasoning_tokens"];g["seconds"]+=x["seconds"]
 out=dict(status="COMPLETE",planned=8,admitted=8,completed=8,schema_valid=8,raw_bytes=sum(x["raw_bytes"] for x in rows),gzip_bytes=sum(x["gzip_bytes"] for x in rows),groups={f"{m}-{a}":{**v,"seconds":round(v["seconds"],3)} for (m,a),v in groups.items()},scores=scores,limitations=["One preselected historical family, one observation per cell; not a population inference.","Producer evidence is source-conditioned and exposes directly relevant measured facts, not a held-out test of automatic end-to-end defect discovery.","QA results and later test contents were withheld; producer facts are not QA verdicts.","Pinned Dekko package with newly resolved transitive dependencies; actual historical dependency lock unavailable.","Artifact byte hashes bind observed generation only; timestamps and root differ on independent regeneration.","Provider-reported usage, no verified billing or compute/energy inference."])
 (ROOT/"report.json").write_text(json.dumps(out,indent=2)+"\n")
 print(json.dumps(out["groups"],indent=2))
if __name__=="__main__":main()
