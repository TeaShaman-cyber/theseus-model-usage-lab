import concurrent.futures
import datetime
import hashlib
import http.client
import json
import pathlib
import sys
import time

sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent))
from packet import packet, source, validate
ROUTES={
 "deepinfra": ("deepinfra-api.int.exe.xyz","/v1/openai/chat/completions","deepseek-ai/DeepSeek-V4.1-Flash-1017",{"reasoning_effort":"low"}),
 "openrouter": ("openrouter.int.exe.xyz","/api/v1/chat/completions","deepseek/deepseek-v4.1-flash-1017",{"reasoning":{"effort":"low"},"provider":{"only":["deepinfra/fp8"],"allow_fallbacks":False,"require_parameters":True}}),
 "bothub": ("bothub-api.int.exe.xyz","/v1/chat/completions","deepseek-v4.1-flash-1017",{"thinking":{"type":"enabled"},"reasoning_effort":"low"})
}
ROUTES["fireworks"] = ("openrouter.int.exe.xyz","/api/v1/chat/completions","deepseek/deepseek-v4.1-flash-1017",{"reasoning":{"effort":"low"},"provider":{"only":["fireworks"],"allow_fallbacks":False,"require_parameters":True}})
def run(route,case):
 host,path,model,extra=ROUTES[route]
 code=source(case) if case in ("a","b") else ("\n".join(source(case[-1]).splitlines()[53:60]) if case in ("fragment-a","fragment-b") else None)
 prompt=packet(code) if code is not None else 'Return exactly one JSON object with the key "answer" and the integer result of 2 + 3. No explanation.'
 if case.startswith("fragment"):
  prompt="Review this Python validation excerpt. Requirement: seconds must be a non-negative finite JSON number. Treat surrounding code as correct. Return exactly JSON with verdict BUG or CLEAN, and evidence (one short sentence).\n"+code
 body=dict(model=model,messages=[{"role":"user","content":prompt}],max_tokens=8192 if case in ("a","b") else 2048,stream=True,stream_options={"include_usage":True},**extra)
 row={"route":route,"case":case,"model":model,"requested":extra,"cap":body["max_tokens"],"prompt_sha256":hashlib.sha256(prompt.encode()).hexdigest(),"started_utc":datetime.datetime.now(datetime.UTC).isoformat(),"status":"INCOMPLETE"}
 start=time.monotonic()
 c=http.client.HTTPSConnection(host,timeout=45)
 final=[]
 try:
  c.request("POST",path,body=json.dumps(body).encode(),headers={"Content-Type":"application/json","Accept":"text/event-stream"})
  r=c.getresponse()
  row["http"]=r.status
  if r.status!=200: return row
  if "text/event-stream" not in r.getheader("Content-Type",""):raise ValueError("not SSE")
  total=0
  while line:=r.readline(65537):
   total+=len(line)
   if total>2097152 or len(line)>65536 or time.monotonic()-start>120:raise TimeoutError("bounded stream")
   if not line.startswith(b"data: "):continue
   if line.strip()==b"data: [DONE]":break
   e=json.loads(line[6:])
   if e.get("error"):row["stream_error"]=True;break
   for k in ("provider","model"):
    if isinstance(e.get(k),str):row["response_"+k]=e[k]
   u=e.get("usage")
   if isinstance(u,dict):
    row["usage"]={k:u[k] for k in ("prompt_tokens","completion_tokens","total_tokens","cost","estimated_cost") if isinstance(u.get(k),(int,float))}
    detail=u.get("completion_tokens_details") or {}
    if isinstance(detail.get("reasoning_tokens"),int):row["reasoning_tokens"]=detail["reasoning_tokens"]
   for choice in e.get("choices",[]):
    d=choice.get("delta") or {}
    s=d.get("reasoning_content") or d.get("reasoning")
    if isinstance(s,str):row["reasoning_chars"]=row.get("reasoning_chars",0)+len(s)
    if isinstance(d.get("content"),str):final.append(d["content"])
    if choice.get("finish_reason"):row["finish"]=choice["finish_reason"]
  row["final_chars"]=sum(map(len,final))
  if row.get("finish")!="stop":return row
  if code is None:row["correct"]=json.loads("".join(final))=={"answer":5}
  else:
   result=json.loads("".join(final))
   if not isinstance(result,dict) or set(result)!={"verdict","evidence"} or result["verdict"] not in ("BUG","CLEAN") or not isinstance(result["evidence"],str) or not 0<len(result["evidence"])<=500:raise ValueError("review shape")
   row["review"]=result
  row["status"]="COMPLETED"
 except (OSError,ValueError,TypeError,KeyError,http.client.HTTPException) as e:
  row["error_class"]=type(e).__name__
  if hasattr(e,"code"):row["rejection"]=e.code
 finally:
  c.close()
  row["seconds"]=round(time.monotonic()-start,3)
  p=pathlib.Path(__file__).parent / ("targeted-"+case+"-"+route+".json")
  p.write_text(json.dumps(row,indent=2)+"\n")
 return row
if __name__=="__main__":
 jobs=[("deepinfra","fragment-a"),("deepinfra","fragment-b")]
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
  for row in pool.map(lambda x:run(*x),jobs):print(json.dumps(row),flush=True)
