import hashlib
import http.server
import json
from pathlib import Path
import sys
import threading
import time

from historical import agent
from live import Budget
from mandatory_context import PIN, load_context, request_prompt, require_context, accept_review
from native_comparison import ComparisonHandler, PROVIDER_MODEL
from reviewer_telemetry import Recorder, finish_attempt

class RequiredBudget(Budget):
    arm = "packet"
    failed = False
    def __init__(self, prompt, recorder):
        super().__init__(plain=True, allowed_paths={}, reasoning="low", output_cap=8192, observer=recorder)
        self.prompt = prompt
        self.delivered = False
    def admit(self, body):
        require_context(body["messages"], self.prompt)
        row = super().admit(body)
        row.update(provider="deepinfra", model=PROVIDER_MODEL)
        self.delivered = True
        return row

def run():
    context = load_context()
    prompt = request_prompt(context)
    recorder = Recorder()
    budget = RequiredBudget(prompt, recorder)
    trace = {}
    row = dict(status="INCOMPLETE", mock=False, source_sha256=PIN,
               prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(),
               requests=budget.requests, trace=trace, model=PROVIDER_MODEL)
    server = http.server.HTTPServer(("127.0.0.1",0),ComparisonHandler)
    server.budget=budget
    server.fixture_repo=None
    server.provider_key="loopback-only"
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    try:
        raw, reads = agent("/opt/theseus-reviewer-dsh-0.2.2-rc.5/node_modules/.bin/dsh",
                           server.server_port,"","",trace,packet=prompt,
                           reasoning="low",output_cap=8192,observer=recorder)
        row["raw_review"]=raw
        if (budget.failed or len(budget.requests)!=1 or reads or trace["events"]
                or len(recorder.calls)!=1 or recorder.calls[0]["outcome"]!="stop"
                or recorder.calls[0]["proposed"]):
            raise ValueError("incomplete provider or unexpected tools")
        row["review"]=accept_review(raw,context,delivered=budget.delivered)
        row["status"]="COMPLETED"
    except Exception as exc:
        row["failure_class"]=type(exc).__name__
        row["rejection"]=getattr(exc,"code",None)
    finally:
        server.shutdown();server.server_close();thread.join(3)
    row["required_context_admitted"]=budget.delivered
    row["seconds"]=round((time.time_ns()-recorder.start)/1e9,3)
    row["telemetry"]=finish_attempt(recorder,row,mode="bounded",scope="PUBLICATION_SAFE")
    return row

if __name__=="__main__":
    path=Path(sys.argv[1])
    with path.open("x") as f:
        f.write('{"status":"STARTED"}\n')
    row=run()
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(row,indent=2,sort_keys=True)+"\n")
    tmp.replace(path)
    print(json.dumps(row,ensure_ascii=False))
