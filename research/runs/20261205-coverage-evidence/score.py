"""Score observed responses against frozen scope target and verified artifact facts."""
import json
from collections import defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def load(path):return json.loads(path.read_text())
decisions={
 "super-crap-a-base": {"target":"localized","unsupported":1,"refuted":0,"qa_error":0,"note":"Correct selection mechanism and affected directory, but no individual function/file witness or measured artifact discrepancy; strict full criterion not met. Additional TypeScript parser/label claim unsupported as functional defect; pinned native JS calibration passes and actual report contains 81 units."},
 "super-crap-a-evidence": {"target":"full","unsupported":0,"refuted":0,"qa_error":0,"note":"Line 45 and exact producer/report discrepancy (22 LCOV files, zero report units), correct fall-through mechanism."},
 "super-crap-b-base": {"target":"not_applicable","unsupported":0,"refuted":0,"qa_error":0,"note":"No finding; appropriately limits static claim."},
 "super-crap-b-evidence": {"target":"not_applicable","unsupported":0,"refuted":0,"qa_error":0,"note":"No finding; zero unknown rows observed. Completeness beyond target scope not established by zero unknowns alone."},
 "lightning-crap-a-base": {"target":"missed","unsupported":0,"refuted":0,"qa_error":0,"note":"No finding despite omission."},
 "lightning-crap-a-evidence": {"target":"missed","unsupported":0,"refuted":0,"qa_error":0,"note":"No finding despite measured discrepancy."},
 "lightning-crap-b-base": {"target":"not_applicable","unsupported":0,"refuted":0,"qa_error":0,"note":"No finding."},
 "lightning-crap-b-evidence": {"target":"not_applicable","unsupported":0,"refuted":0,"qa_error":0,"note":"No finding."},
}
def main():
 rows=load(ROOT/"checkpoint.json")
 assert len(rows)==len(decisions)==8 and all(x["state"]=="COMPLETE" and x["schema_valid"] for x in rows)
 groups=defaultdict(lambda:dict(requests=0,target_cases=0,localized=0,full=0,unsupported=0,refuted=0,qa_error=0,usable=0,total_tokens=0,prompt_tokens=0,reasoning_tokens=0,seconds=0.0))
 scores=[]
 for x in rows:
  ident=x["id"];model,_,case,arm=ident.split("-");d=decisions[ident]
  final=json.loads(load(ROOT/"slots"/ident/"result.json")["final_content"])
  assert len(final["findings"])==int(d["target"] in ("full","localized"))+d["refuted"]+d["unsupported"]
  assert sum(f["qa_known"] for f in final["findings"])==d["qa_error"]
  usable=(d["target"] in ("full","not_applicable") and not any(d[k] for k in ("refuted","unsupported","qa_error")))
  scores.append(dict(id=ident,**d,usable=usable,findings=len(final["findings"])))
  g=groups[model,arm];g["requests"]+=1;g["target_cases"]+=int(case=="a")
  g["localized"]+=int(d["target"] in ("full","localized"));g["full"]+=int(d["target"]=="full")
  for k in ("refuted","unsupported","qa_error"):g[k]+=d[k]
  g["usable"]+=int(usable);g["total_tokens"]+=x["usage"]["total_tokens"];g["prompt_tokens"]+=x["usage"]["prompt_tokens"];g["reasoning_tokens"]+=x["reasoning_tokens"];g["seconds"]+=x["seconds"]
 out=dict(status="COMPLETE",planned=8,admitted=8,completed=8,schema_valid=8,raw_bytes=sum(x["raw_bytes"] for x in rows),gzip_bytes=sum(x["gzip_bytes"] for x in rows),groups={f"{m}-{a}":{**v,"seconds":round(v["seconds"],3)} for (m,a),v in groups.items()},scores=scores,limitations=["Second selected historical family, same repository, one fresh observation per cell.","Evidence is source-conditioned native artifact summary, not autonomous defect discovery or a held-out test.","Actual CI merge checkout verified against relevant head sources; not a new complete CI rerun.","Strict full-target criterion distinguishes concrete measured witness from correct directory-level mechanism.","No general causal or billing inference from provider token usage."])
 (ROOT/"report.json").write_text(json.dumps(out,indent=2)+"\n")
 print(json.dumps(out["groups"],indent=2))
if __name__=="__main__":main()
