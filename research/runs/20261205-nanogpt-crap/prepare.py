"""Freeze NanoGPT family screen using the previous exact crap prompts and transport."""
import hashlib
import json
from pathlib import Path
import ast

ROOT=Path(__file__).resolve().parent
DONOR=ROOT.parent/"20261205-coverage-evidence"
VERIFY=ROOT.parent/"20261205-coverage-evidence"
CANDIDATES={
 "glm": ("z-ai/glm-5.4:thinking","full target and completed pair; lowest pair tokens among target-detecting pairs"),
 "mimo": ("xiaomi/mimo-v2.6-pro","full target and clean control; fastest strict clean pair"),
 "stepfun": ("stepfun/step-3.7-flash:thinking","full target and clean control"),
 "minimax": ("minimax/minimax-m4","full target and completed pair"),
 "deepseek-flash": ("deepseek/deepseek-v4.1-flash-1017:thinking","full target and completed pair"),
 "hy4": ("tencent/hy4-preview","full target and clean control"),
}
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(d):return json.dumps(d,ensure_ascii=False,indent=2)+"\n"
def compact(d):return json.dumps(d,ensure_ascii=False,separators=(",",":")).encode()
def build():
 catalog=json.loads((ROOT/"catalog.json").read_bytes()); ids={m["id"]:m for m in catalog["data"]}
 assert len(ids)==len(catalog["data"])
 selected=[]
 for key,(mid,reason) in CANDIDATES.items():
  m=ids[mid]
  assert m["context_length"]>=65536
  assert m["max_output_tokens"] is None or m["max_output_tokens"]>=32768
  selected.append(dict(key=key,id=mid,reason=reason,context_length=m["context_length"],max_output_tokens=m["max_output_tokens"],description=m.get("description")))
 (ROOT/"candidates.json").write_text(dump(selected))
 schedule=[]
 for key,case in [(key,"a" if i%2==0 else "b") for i,key in enumerate(CANDIDATES)]+[(key,"b" if i%2==0 else "a") for i,key in enumerate(CANDIDATES)]:
  mid=CANDIDATES[key][0]; old=DONOR/"slots"/f"super-crap-{case}-base"
  raw=(old/"plan.json").read_bytes(); oldpin=sha(raw); d=json.loads(raw); q=d["request"]; w=q["wire"]; oldprompt=w["messages"][0]["content"]
  w.pop("reasoning_effort",None)
  w.update(model=mid,max_tokens=32768)
  ident=f"{key}-crap-{case}"
  q.update(id=ident,arm="second-family",profile=key,wire_sha256=sha(compact(w)))
  assert sha(oldprompt.encode())==q["prompt_sha256"]
  d.update(prior_plan_sha256=oldpin,provider="NanoGPT subscription",catalog_sha256=sha((ROOT/"catalog.json").read_bytes()))
  content=dump(d).encode(); pin=sha(content)
  slot=ROOT/"slots"/ident; slot.mkdir(parents=True)
  (slot/"plan.json").write_bytes(content)
  body=(old/"probe.py").read_text()
  assert body.count(oldpin)==1
  body=body.replace(oldpin,pin).replace("nvidia/nemotron-3.5-super-vl-120b-a12b",mid).replace("nvidi-nim.int.exe.xyz","nanogpt.int.exe.xyz").replace('"/v1/chat/completions"','"/api/v1/chat/completions"')
  ast.parse(body); (slot/"probe.py").write_text(body)
  schedule.append(dict(id=ident,model=key,family="crap",case=case,arm="second-family",plan_sha256=pin,wire_sha256=q["wire_sha256"]))
 assert len(schedule)==12
 (ROOT/"schedule.json").write_text(dump(dict(status="FROZEN_BEFORE_INFERENCE",order=schedule,max_attempts=len(schedule),max_concurrency=6,stop="No retries, no paid fallback. Check subscription-only/quota before every new admission cycle; stop on positive cost or unknown billing. Incomplete model slots are distinct transport outcomes, not permission to retry.")))
 (ROOT/"verify.py").write_text((VERIFY/"verify.py").read_text())
if __name__=="__main__":build()
