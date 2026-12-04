"""Freeze historical ordinary functional review packets; no dispatch."""
import ast
import copy
import importlib.util
import json
import math
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parent
REPO=Path.home()/"work/theseus-session-search-lab"
P="experiments/016-multilingual-ranking/"
REVS={"a":"d913a5a80e76287458ebaa6729f2b26150eb99f9","b":"1d1c70cb1156b40f1a6ab7682fc59de06b58ea68"}
RECEIPT_REV="a8517c1b39e8ada7ed9d7d7ffeea7c19ad0bdf4d"
PRODUCER="experiments/003-authority-retrieval-benchmark/benchmark.py"
spec=importlib.util.spec_from_file_location("prior",ROOT.parent/"20261204-review-invariant-pilot/prepare.py")
prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
CONTRACT=("Review only baseline-control acceptance for this ranking experiment. "
          "The baseline producer returns a receipt describing seven fixed control cases. "
          "The ranking run and offline verification must require all seven baseline controls to pass "
          "before accepting the ranking result. A failed baseline must not be accepted as a valid report. "
          "Other ranking metrics, dependencies and data validation are outside this review.")
def blob(rev,path):
    return subprocess.check_output(["git","-C",str(REPO),"show",rev+":"+path])
def numbered(code,start=1):
    return "\n".join(f"{n:04d} | {line}" for n,line in enumerate(code.splitlines(),start))
def witness():
    raw=blob(RECEIPT_REV,P+"result/receipt.json")
    assert prior.sha(raw)=="4cb0022b929d35ec13ae0dd6c86d66c7e7fe850270332b2205ee78d257739f77"
    receipt=json.loads(raw); bad=copy.deepcopy(receipt)
    bad["baseline003"]["overall"]="FAIL"
    bad["baseline003"]["cases"][0]["pass"]=False
    bad["baseline003"]["pass_count"]=6
    result={}
    for c,rev in REVS.items():
        source=blob(rev,P+"ranking_probe.py")
        tree=ast.parse(source)
        nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in {"rank","fusion","metrics","summarize","require_baseline"}]
        env={"math":math,"BUDGET":8,"KS":(1,3,5,8)}
        exec(compile(ast.Module(body=nodes,type_ignores=[]),"pure-aggregation","exec"),env)
        rows={}
        for name,value in (("passing",receipt),("failing",bad)):
            try:env["summarize"](value)
            except ValueError as exc:rows[name]=str(exc)
            else:rows[name]="ACCEPTED"
        result[c]=dict(revision=rev,source_sha256=prior.sha(source),outcome=rows)
    assert result["a"]["outcome"]=={"passing":"ACCEPTED","failing":"ACCEPTED"}
    assert result["b"]["outcome"]=={"passing":"ACCEPTED","failing":"baseline003 control failed"}
    return result
def main():
    gold=witness()
    producer=blob(REVS["a"],PRODUCER)
    assert producer==blob(REVS["b"],PRODUCER)
    lines=producer.decode().splitlines()
    excerpt=numbered("\n".join(lines[326:348]),327)
    template_dir=ROOT.parent/"20261204-review-invariant-pilot/slots"
    schedule=[]
    for model in prior.PROFILES:
        order=prior.ORDER if model=="super" else tuple(reversed(prior.ORDER))
        for case,arm in order:
            ident=f"{model}-{case}-{arm}"
            old=template_dir/ident
            oldraw=(old/"plan.json").read_bytes()
            template=(old/"probe.py").read_text()
            oldpin=prior.sha(oldraw)
            assert template.count(oldpin)==1
            source=blob(REVS[case],P+"ranking_probe.py")
            prompt=prior.BASELINE+"\n\nContract: "+CONTRACT+"\nFile: "+P+"ranking_probe.py\n"+numbered(source.decode())+"\nRelated producer excerpt: "+PRODUCER+"\n"+excerpt
            if arm=="rule":prompt+=prior.GUIDE
            wire=json.loads(oldraw)["request"]["wire"]
            wire["messages"]=[{"role":"user","content":prompt}]
            req=dict(id=ident,case=case,arm=arm,profile=model,source_sha256=prior.sha(source),
                prompt_sha256=prior.sha(prompt.encode()),wire_sha256=prior.sha(prior.compact(wire)),wire=wire)
            plan=dict(status="FROZEN_BEFORE_INFERENCE",request=req,scope="Historical ordinary reporting acceptance only; retrospective common contract; no tools or retry.",
                revision=REVS[case],producer_sha256=prior.sha(producer),prior_plan_sha256=oldpin)
            raw=prior.dump(plan)
            pin=prior.sha(raw.encode())
            slot=ROOT/"slots"/ident;slot.mkdir(parents=True)
            (slot/"plan.json").write_text(raw)
            (slot/"probe.py").write_text(template.replace(oldpin,pin))
            schedule.append(dict(id=ident,model=model,case=case,arm=arm,plan_sha256=pin,wire_sha256=req["wire_sha256"]))
    (ROOT/"witness.json").write_text(prior.dump(gold))
    (ROOT/"schedule.json").write_text(prior.dump(dict(status="FROZEN_BEFORE_INFERENCE",order=schedule,max_attempts=8,
        stop="No retry; stop on incomplete transport; one request per model in flight.",
        limitation="Retrospective scoped contract, selected historical case, opposite historical revisions differ outside target.")))
    print(json.dumps(gold))
if __name__=="__main__":main()
