"""Freeze a paired historical report scope contrast before dispatch."""
import importlib.util
import json
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parent
REPO=Path.home()/"work/theseus-session-search-lab"
REVS={"a":"e7331a26746322e8d6bd0ffec93921f8f7a2ec3a","b":"c00199a905a3e922c04a8190e43ba576921beeb3"}
PATHS=("qa/crap/README.md","qa/crap/run.sh","qa/crap/report.py")
PRIOR=ROOT.parent/"20261204-review-invariant-pilot"
spec=importlib.util.spec_from_file_location("prior",PRIOR/"prepare.py")
prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)

def git(*args):
    return subprocess.check_output(["git","-C",str(REPO),*args])

def packet(case):
    rev=REVS[case]
    docs=git("show",REVS["a"]+":"+PATHS[0])
    producer=git("show",rev+":"+PATHS[1])
    report=git("show",rev+":"+PATHS[2])
    roster=git("ls-tree","-r","--name-only",rev,"session_search","scripts").decode().splitlines()
    roster=[p for p in roster if p.endswith(".py")]
    assert any(p.startswith("scripts/") for p in roster)
    materials={PATHS[0]:docs,PATHS[1]:producer,PATHS[2]:report}
    parts=["Project materials:"]
    for name,b in materials.items():
        parts.append("File: "+name+"\n"+"\n".join(f"{i:04d} | {s}" for i,s in enumerate(b.decode().splitlines(),1)))
    parts.append("Tracked Python paths in session_search and scripts:\n"+"\n".join(roster))
    return "\n\n".join(parts),{name:prior.sha(b) for name,b in materials.items()}

def main():
    a,ha=packet("a"); b,hb=packet("b")
    assert ha[PATHS[0]]==hb[PATHS[0]] and ha[PATHS[1]]==hb[PATHS[1]] and ha[PATHS[2]]!=hb[PATHS[2]]
    evidence=(ROOT.parent/"20261204-historical-report-scope/evidence.json").read_bytes()
    e=json.loads(evidence)
    assert [(r["source_revision"],r["test_revision"],r["exit"]) for r in e["replays"]]==[(REVS["a"],REVS["a"],0),(REVS["a"],REVS["b"],1),(REVS["b"],REVS["a"],0),(REVS["b"],REVS["b"],0)]
    assert e["replays"][0]["source_sha256"]==ha[PATHS[2]] and e["replays"][-1]["source_sha256"]==hb[PATHS[2]]
    # Preserve the original generic review wording, except plural scope.
    rubric=prior.BASELINE.replace("supplied module","supplied project materials").replace("stated contract and source","project documentation and source")
    schedule=[]
    for model in prior.PROFILES:
        order=prior.ORDER if model=="super" else tuple(reversed(prior.ORDER))
        for case,arm in order:
            ident=f"{model}-{case}-{arm}"
            old=PRIOR/"slots"/ident
            oldraw=(old/"plan.json").read_bytes()
            template=(old/"probe.py").read_text()
            oldpin=prior.sha(oldraw)
            assert template.count(oldpin)==1
            materials,hashes=packet(case)
            prompt=rubric+"\n\n"+materials
            if arm=="rule":prompt+=prior.GUIDE
            wire=json.loads(oldraw)["request"]["wire"]
            wire["messages"]=[{"role":"user","content":prompt}]
            req=dict(id=ident,case=case,arm=arm,profile=model,source_sha256=prior.sha(materials.encode()),prompt_sha256=prior.sha(prompt.encode()),wire_sha256=prior.sha(prior.compact(wire)),wire=wire)
            plan=dict(status="FROZEN_BEFORE_INFERENCE",request=req,revision=REVS[case],file_sha256=hashes,prior_plan_sha256=oldpin)
            raw=prior.dump(plan);pin=prior.sha(raw.encode())
            slot=ROOT/"slots"/ident;slot.mkdir(parents=True)
            (slot/"plan.json").write_text(raw)
            # Retain exact response bytes as delivered by the HTTP body reader.
            template=template.replace(oldpin,pin).replace("from contextlib import ExitStack","from contextlib import ExitStack\nimport gzip")
            before="    for _, event in read_sse(reader, evidence, max_stream=32 * 1024 * 1024):"
            assert template.count(before)==1
            template=template.replace(before,"    for _, event in read_sse(reader, evidence, max_stream=32 * 1024 * 1024):")
            needle="def collect(reader, row, elapsed):"
            assert template.count(needle)==1
            template=template.replace(needle,"""class CapturedReader:
    def __init__(self, reader, capture):
        self.reader = reader
        self.capture = capture
    def readline(self, limit):
        data = self.reader.readline(limit)
        self.capture.write(data)
        return data


def collect(reader, row, elapsed):""")
            needle='                collect(DeadlineReader(response, check), row, elapsed)'
            assert template.count(needle)==1
            template=template.replace(needle,'''                with gzip.open(ROOT / "provider-response.sse.gz", "xb") as capture:
                    collect(CapturedReader(DeadlineReader(response, check), capture), row, elapsed)''')
            needle='    row["seconds"] = round(elapsed(), 3)'
            assert template.count(needle)==1
            template=template.replace(needle,'''    capture = ROOT / "provider-response.sse.gz"
    if capture.exists():
        row["capture_sha256"] = sha(capture.read_bytes())
        row["response_sha256"] = sha(gzip.decompress(capture.read_bytes()))
    row["seconds"] = round(elapsed(), 3)''')
            (slot/"probe.py").write_text(template)
            schedule.append(dict(id=ident,model=model,case=case,arm=arm,plan_sha256=pin,wire_sha256=req["wire_sha256"]))
    (ROOT/"schedule.json").write_text(prior.dump(dict(status="FROZEN_BEFORE_INFERENCE",order=schedule,max_attempts=8,stop="No retries; stop new admission on incomplete transport; one in flight per model.",evaluator_evidence_sha256=prior.sha(evidence),limitation="Selected historical case; original documentation common to both; source roster selects report scope, not whole repository.")))
    print("prepared",len(schedule),"slots",ha,hb)
if __name__=="__main__":main()
