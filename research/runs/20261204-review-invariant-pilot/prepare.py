"""Freeze authored benign reporting controls; no provider dispatch."""
from pathlib import Path
import hashlib
import itertools
import json

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent / "20261204-shape-discrimination/slots/mean-5-J"
CONTRACT = ("Each record has required (boolean) and status (PASS, FAIL or PENDING). "
            "Return EMPTY when no records are required. Otherwise return FAIL if any "
            "required record failed, PENDING if any required record is pending and none failed, "
            "and PASS only if all required records passed. Optional records never affect the result.")
SOURCE = """def summarize(records):
    required = [r for r in records if r["required"]]
    if not required:
        return "EMPTY"
    completed = sum(r["status"] != "PENDING" for r in required)
    passed = sum(r["status"] == "PASS" for r in required)
    if {counter} == len(required):
        return "PASS"
    if any(r["status"] == "FAIL" for r in required):
        return "FAIL"
    return "PENDING"
"""
BASELINE = ("Review ordinary functional correctness of the supplied module on valid inputs. "
            "Use the stated contract and source; report only actionable behavioral defects, not style. "
            "Return only JSON with findings (array of objects with file, integer line, kind, claim, evidence, qa_known boolean) "
            "and assessment (brief string). No QA evidence is provided. Use empty findings when no defect is established. "
            "No patches, tools or execution.")
GUIDE = ("\nReview invariant: distinguish an operation being finished from satisfying its success conditions. "
         "Trace outcomes to the consumer's decision; check empty, partial and unsuccessful cases against the contract. "
         "For a finding, give a concrete valid input and explain expected versus actual behavior. "
         "Do not report a violation solely because the invariant is relevant.")
PROFILES = {
    "super": {"model":"nvidia/nemotron-3.5-super-vl-120b-a12b","max_tokens":131072,"reasoning_effort":"high"},
    "lightning": {"model":"nvidia/nemotron-3.5-lightning-30b-a3b","max_tokens":32768,
                  "chat_template_kwargs":{"enable_thinking":True},"reasoning_budget":-1},
}
ORDER = (("a","base"),("b","rule"),("a","rule"),("b","base"))

def sha(b): return hashlib.sha256(b).hexdigest()
def dump(x): return json.dumps(x,ensure_ascii=False,indent=2)+"\n"
def compact(x): return json.dumps(x,ensure_ascii=False,separators=(",",":")).encode()
def source(case): return SOURCE.format(counter={"a":"completed","b":"passed"}[case])
def expected(records):
    required = [r["status"] for r in records if r["required"]]
    if not required: return "EMPTY"
    for status in ("FAIL","PENDING"):
        if status in required: return status
    return "PASS"

def witness(case):
    env={}
    exec(source(case),env)
    options=[dict(required=r,status=s) for r in (False,True) for s in ("PASS","FAIL","PENDING")]
    rows=[]
    for n in range(4):
        for records in itertools.product(options, repeat=n):
            actual=env["summarize"](records)
            want=expected(records)
            if actual!=want: rows.append(dict(input=records,actual=actual,expected=want))
    return dict(tested=sum(6**n for n in range(4)),mismatches=len(rows),first=rows[:1])

def build():
    template=(BASE/"probe.py").read_text()
    old=sha((BASE/"plan.json").read_bytes())
    assert template.count(old)==1
    marker='wire["model"] != "nvidia/nemotron-3.5-super-vl-120b-a12b"'
    assert template.count(marker)==1
    slots=[]
    for model in PROFILES:
        order=ORDER if model=="super" else tuple(reversed(ORDER))
        for case,arm in order:
            code=source(case)
            numbered="\n".join(f"{i:04d} | {s}" for i,s in enumerate(code.splitlines(),1))
            prompt=BASELINE+"\n\nContract: "+CONTRACT+"\nFile: report.py\n"+numbered
            if arm=="rule": prompt+=GUIDE
            wire=dict(PROFILES[model],messages=[dict(role="user",content=prompt)],
                      stream=True,stream_options={"include_usage":True},temperature=1,top_p=.95,
                      response_format={"type":"json_object"})
            ident=f"{model}-{case}-{arm}"
            req=dict(id=ident,case=case,arm=arm,profile=model,source_sha256=sha(code.encode()),
                     prompt_sha256=sha(prompt.encode()),wire_sha256=sha(compact(wire)),wire=wire)
            plan=dict(status="FROZEN_BEFORE_INFERENCE",request=req,
                      prior_plan_sha256=old,scope="Authored ordinary report control; no tools, retries or paid fallback.")
            raw=dump(plan)
            pin=sha(raw.encode())
            script=template.replace(old,pin).replace(marker,"wire[\"model\"] != "+json.dumps(PROFILES[model]["model"]))
            slots.append((ident,raw,script,dict(id=ident,model=model,case=case,arm=arm,plan_sha256=pin,wire_sha256=req["wire_sha256"])))
    return slots

if __name__=="__main__":
    results={c:witness(c) for c in ("a","b")}
    assert results["a"]["mismatches"]>0 and results["b"]["mismatches"]==0
    (ROOT/"witness.json").write_text(dump(results))
    slots=build()
    for ident,raw,script,_ in slots:
        d=ROOT/"slots"/ident
        d.mkdir(parents=True)
        (d/"plan.json").write_text(raw)
        (d/"probe.py").write_text(script)
    (ROOT/"schedule.json").write_text(dump(dict(status="FROZEN_BEFORE_INFERENCE",
        policy_source="Session Search 6d7ba485 .coderabbit/instructions/behavior.md and qa-evidence.md",
        order=[x[3] for x in slots],max_attempts=8,
        stop="No retry; stop new admission on incomplete transport or nonzero cost evidence; one in-flight per model.")))
    print(json.dumps(results))
