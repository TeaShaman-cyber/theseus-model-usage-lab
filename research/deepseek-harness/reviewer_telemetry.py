"""Metadata-only OTLP bridge for the trusted DSH keyless fixture.
No SDK install, credentials, LLM judge, or content export.
"""
from collections import Counter
import hashlib
import json
import secrets
import subprocess
import tempfile
import threading
import time
import urllib.request

ENDPOINTS = {
    "grafana": ("https://dreaming-grafana-otlp-v2.int.exe.xyz/otlp/v1/traces", {}),
    "langfuse": ("https://reviewer-langfuse.int.exe.xyz/api/public/otel/v1/traces",
                 {"x-langfuse-ingestion-version": "4"}),
}
TOOLS = {"read", "grep", "bash", "glob"}
FINISH = {"stop", "tool_calls", "length", "content_filter"}


def evaluate(facts):
    return {"completion_integrity": int(facts["completed"]),
            "tool_call_integrity": int(facts["correlated"])}


def attributes(values):
    return [{"key": k, "value": {"intValue": str(v)} if type(v) is int else
             {"boolValue": v} if type(v) is bool else {"stringValue": v}}
            for k, v in values.items()]


def project(events, calls, start, end, exit_code, validated, release):
    trace_id, root = secrets.token_hex(16), secrets.token_hex(8)
    spans = []
    def add(name, typ, a, b, attrs, ok=True, parent=root):
        row = {"traceId": trace_id, "spanId": secrets.token_hex(8) if parent else root,
               "name": name, "kind": 1, "startTimeUnixNano": str(a),
               "endTimeUnixNano": str(max(a, b)),
               "attributes": attributes({"langfuse.observation.type":typ,
                                          "evidence.scope":"SYNTHETIC_FIXTURE", **attrs}),
               "status":{"code":1 if ok else 2}}
        if parent:
            row["parentSpanId"] = parent
        spans.append(row)
        return row

    requested = Counter((cid, name) for c in calls for cid, name in c["proposed"])
    observed = Counter((e.get("callId"), e.get("tool")) for _,e in events if e["type"]=="tool_call")
    results = Counter(e.get("callId") for _,e in events if e["type"]=="tool_result")
    ids = Counter(cid for cid, _ in requested)
    unique = (all(n == 1 for n in requested.values())
              and all(n == 1 for n in observed.values())
              and all(n == 1 for n in ids.values())
              and all(isinstance(cid, str) and cid for cid in ids))
    open_calls = set()
    ordered = True
    for _, event in events:
        cid = event.get("callId")
        if event["type"] == "tool_call":
            open_calls.add(cid)
        elif event["type"] == "tool_result":
            if cid not in open_calls:
                ordered = False
            open_calls.discard(cid)
    correlated = (unique and ordered and not open_calls
                  and requested == observed and results == Counter(cid for cid, _ in observed))
    final = events[-1][1] if events else {}
    first = events[0][1] if events else {}
    completed = bool(validated and exit_code == 0 and first.get("type") == "session"
                     and final.get("type") == "final" and first.get("sessionId")
                     and first.get("sessionId") == final.get("sessionId")
                     and (final.get("reason") or {}).get("kind") == "completed")
    facts = {"completed":completed,"correlated":correlated,"model_calls":len(calls),
             "tool_requested":sum(requested.values()),"tool_observed":sum(observed.values()),
             "tool_results":sum(results.values()),"tool_errors":0}
    def call_key(cid):
        return hashlib.sha256((trace_id + ":" + str(cid)).encode()).hexdigest()[:24]

    for c in calls:
        finish = c["finish"] if c["finish"] in FINISH else "unknown"
        attrs = {"gen_ai.operation.name":"chat","gen_ai.provider.name":"mock",
                 "gen_ai.request.model":"deepseek-v4.1-flash-1017",
                 "reviewer.finish":finish,"reviewer.mock":True,
                 "reviewer.proposed_count":len(c["proposed"]),
                 "reviewer.proposed_keys":json.dumps([call_key(cid) for cid, _ in c["proposed"]])}
        for src,dst in (("prompt_tokens","input"),("completion_tokens","output")):
            if type(c.get("usage",{}).get(src)) is int:
                attrs["gen_ai.usage."+dst+"_tokens"]=c["usage"][src]
        add("reviewer.model","generation",c["start"],c["end"],attrs,finish!="unknown")
    pending = {}
    for ts,event in events:
        cid=event.get("callId")
        if event["type"]=="tool_call":
            pending[cid]=(ts,event)
        elif event["type"]=="tool_result" and cid in pending:
            a,call=pending.pop(cid)
            name=call.get("tool")
            name=name if name in TOOLS else "unknown"
            outcome="completed" if event.get("status")=="completed" else "error"
            if "[sandbox: file access denied under read-only mode]" in str(event.get("result","")):
                outcome="denied"
            facts["tool_errors"]+=int(outcome!="completed")
            add("tool."+name,"tool",a,ts,{"gen_ai.operation.name":"execute_tool",
                "gen_ai.tool.name":name,"reviewer.call_key":call_key(cid),
                "reviewer.call_index":sum(s["name"].startswith("tool.") for s in spans)+1,
                "reviewer.tool_outcome":outcome,"reviewer.timing":"ndjson_arrival"},outcome=="completed")
    for cid,(a,call) in pending.items():
        name=call.get("tool")
        add("tool."+(name if name in TOOLS else "unknown"),"tool",a,end,
            {"reviewer.tool_outcome":"missing_result","reviewer.timing":"ndjson_arrival","reviewer.call_key":call_key(cid)},False)
    add("reviewer.keyless","agent",start,end,{"gen_ai.operation.name":"invoke_agent",
        "reviewer.mock":True,"langfuse.observation.output":json.dumps(facts,sort_keys=True),
        **{"reviewer."+k:v for k,v in facts.items()}},completed and correlated,parent=None)
    spans.insert(0,spans.pop())
    return {"resourceSpans":[{"resource":{"attributes":attributes({
        "service.name":"theseus-deepseek-reviewer","service.version":release,
        "deployment.environment.name":"reviewer-lab"})},"scopeSpans":[
        {"scope":{"name":"theseus.reviewer.keyless"},"spans":spans}]}]},facts


class Recorder:
    def __init__(self):
        self.events=[]
        self.calls=[]
        self.start=time.time_ns()

    def model(self,start,end,body,delta,finish,usage):
        self.calls.append({"start":start,"end":end,"model":body.get("model"),
            "finish":finish,"usage":usage,
            "proposed":[(x["id"],x["function"]["name"]) for x in delta.get("tool_calls",[])]})

    def run(self, args, *, cwd, env, timeout):
        lines=[]
        with tempfile.TemporaryFile(mode="w+t") as err:
            with subprocess.Popen(args,cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=err,text=True) as proc:
                def read():
                    for line in proc.stdout:
                        lines.append(line)
                        try:
                            self.events.append((time.time_ns(),json.loads(line)))
                        except ValueError:
                            pass
                reader=threading.Thread(target=read,daemon=True)
                reader.start()
                try:
                    proc.wait(timeout=timeout)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
                    raise
                finally:
                    reader.join(timeout=3)
                err.seek(0)
                return subprocess.CompletedProcess(args,proc.returncode,"".join(lines),err.read())


def export(payload):
    result={}
    for name,(url,headers) in ENDPOINTS.items():
        try:
            req=urllib.request.Request(url,data=json.dumps(payload).encode(),
                headers={"Content-Type":"application/json",**headers},method="POST")
            with urllib.request.urlopen(req,timeout=8) as response:
                result[name]=response.status
                # Do not log provider response bodies (may include project identifiers).
                if name=="grafana":
                    partial=json.loads(response.read(4096)).get("partialSuccess",{})
                    if int(partial.get("rejectedSpans",0)):
                        result[name]="PARTIAL"
        except (OSError,ValueError) as exc:
            result[name]=type(exc).__name__
    return result
