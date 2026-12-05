"""Freeze a four-call Lightning contrast; previous evidence wire versus appended relation."""
import ast
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PREV=ROOT.parent/"20261205-coverage-evidence"
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(o):return json.dumps(o,ensure_ascii=False,indent=2)+"\n"
def compact(o):return json.dumps(o,ensure_ascii=False,separators=(",",":")).encode()
def relation_text(d):
    r=d["relation"]
    return "\n".join([
      "Computed candidate relation on the same pinned artifacts (not a QA verdict):",
      "Universe: tracked Python files in coverage.ini source roots. Eligible file proxy: at least one AST FunctionDef or AsyncFunctionDef. Exclusion: zero definitions. Unknown: parse failure. This does not equate Python AST definition count to Crapper unit count. Consumer: distinct Python paths with at least one report row.",
      f"eligible matched files: {len(r['matched'])}; eligible minus consumer: {len(r['missing'])}; excluded: {len(r['excluded'])}; unknown: {len(r['unknown'])}; consumer minus universe: {len(r['unexpected'])}; excluded present in consumer: {len(r['excluded_but_present'])}.",
      "Eligible minus consumer (path | AST definitions | LCOV SF present):",
      *[f"{p} | {d['rows'][p]['ast_function_defs']} | {d['rows'][p]['lcov_present']}" for p in r["missing"]],
      "Excluded paths (zero AST definitions): "+(", ".join(r["excluded"]) or "none"),
      "Unknown paths: "+(", ".join(r["unknown"]) or "none"),
      "Consumer minus universe: "+(", ".join(r["unexpected"]) or "none"),
      "Excluded present in consumer: "+(", ".join(r["excluded_but_present"]) or "none"),
      "Universe minus LCOV SF: "+(", ".join(d["lcov_relation"]["missing"]) or "none"),
    ])
def build():
    schedule=[]
    for case,arm in (("b","evidence"),("a","relation"),("b","relation"),("a","evidence")):
        ident=f"lightning-crap-{case}-{arm}"
        old=PREV/"slots"/f"lightning-crap-{case}-evidence"
        oldraw=(old/"plan.json").read_bytes()
        plan=json.loads(oldraw)
        q=plan["request"]
        oldwire=q["wire_sha256"]
        oldprompt=q["wire"]["messages"][0]["content"]
        relation=(ROOT/f"coverage-{case}.json").read_bytes()
        d=json.loads(relation);assert d["source_revision"]==plan["revision"]
        prompt=oldprompt if arm=="evidence" else oldprompt+"\n\n"+relation_text(d)
        q.update(id=ident,arm=arm,prompt_sha256=sha(prompt.encode()))
        q["wire"]["messages"]=[{"role":"user","content":prompt}]
        q["wire_sha256"]=sha(compact(q["wire"]))
        if arm=="evidence":assert oldwire==q["wire_sha256"]
        plan.update(prior_plan_sha256=sha(oldraw),relation_sha256=sha(relation) if arm=="relation" else None)
        raw=dump(plan).encode();pin=sha(raw)
        slot=ROOT/"slots"/ident;slot.mkdir(parents=True)
        (slot/"plan.json").write_bytes(raw)
        template=(old/"probe.py").read_text();assert template.count(sha(oldraw))==1
        template=template.replace(sha(oldraw),pin);ast.parse(template)
        (slot/"probe.py").write_text(template)
        schedule.append(dict(id=ident,model="lightning",family="crap",case=case,arm=arm,plan_sha256=pin,wire_sha256=q["wire_sha256"]))
    (ROOT/"schedule.json").write_text(dump(dict(status="FROZEN_BEFORE_INFERENCE",order=schedule,max_attempts=4,stop="No retries, stop on incomplete transport/nonzero reported cost; one in flight; no paid fallback.")))
    for f in ("verify.py","advance.py"):
        body=(PREV/f).read_text().replace("mul-coverage-","mul-relation-")
        (ROOT/f).write_text(body)
if __name__=="__main__":build()
