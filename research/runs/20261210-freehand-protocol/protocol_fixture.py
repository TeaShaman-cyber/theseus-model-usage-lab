"""Offline protocol experiment using upstream's actual runtime and test provider."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
from contextlib import ExitStack

P=Path(__file__).resolve().parent
UP=P/"upstream"
H=P/"relay-qualified/research/deepseek-harness"
sys.path[:0]=[str(H),str(UP/"tests"),str(UP/"src")]
from fakes import make_session
from fake_providers import FakeChat
from freehand.runtime.calltrace import Reader
from freehand_relay import FreehandBudget,freehand_server,GLM_MODEL
from reviewer_telemetry import Recorder
from network_deadline import NetworkDeadlines

def digest(data):
    return hashlib.sha256(data).hexdigest()

def head(p):
    return subprocess.check_output(["git","-C",str(p),"rev-parse","HEAD"],text=True).strip()

assert head(UP)=="114545c3dfeaaa4c89a002c44178c88658ffd7d1"
assert head(H)=="4428213b383bc85e0eeea1da71daee66d8f1865a"
os.umask(0o077)
O=P/"protocol-fixture"
O.mkdir()

def second(body):
    messages=body["messages"]
    assert any(m.get("role")=="assistant" and m.get("reasoning_content")=="synthetic reasoning marker" for m in messages)
    assert any(m.get("role")=="tool" and "SYNTHETIC-EVIDENCE-37" in m.get("content","") for m in messages)
    return {"content":"Fixture value: 37."}

def run(arm):
    root=O/arm
    root.mkdir()
    custody=root/"custody"
    custody.mkdir()
    with ExitStack() as stack:
        provider=FakeChat([
            {"reasoning":"synthetic reasoning marker","tool_calls":[("bash",{
                "command":"cat example.txt","description":"Read fixture","timeout_s":5})]},
            second,
        ])
        stack.callback(provider.close)
        recorder=Recorder()
        budget=FreehandBudget(recorder,output_cap=4096,max_requests=2,mock=True)
        if arm=="relay":
            relay=freehand_server(budget,custody,mock_port=provider.httpd.server_address[1],
                                  deadlines=NetworkDeadlines(5,5,10))
            t=threading.Thread(target=relay.serve_forever,daemon=True);t.start()
            stack.callback(relay.server_close);stack.callback(t.join,3);stack.callback(relay.shutdown)
            url=f"http://127.0.0.1:{relay.server_port}/v1"
        else:
            url=provider.url+"/v1"
        s=make_session(root,url,provider="openai-chat",model=GLM_MODEL,auth="none",
            reasoning_effort=None,request_extra={"reasoning_effort":"high"},
            send_reasoning=True,max_output_tokens=4096,max_turns=3,
            request_max_retries=0,stream_max_retries=0,unbounded_connection_retries=False,
            stream_idle_timeout_ms=10000,compaction={"enabled":False})
        (root/"work/example.txt").write_text("SYNTHETIC-EVIDENCE-37\n")
        (s/"task.md").write_text("Greetings, friend! Read example.txt and report its value. Thank you.\n")
        proc=subprocess.run([sys.executable,"-I","-B",str(s/"src/agent.py")],
            cwd=root/"work",env={"PATH":"/usr/bin:/bin","HOME":str(root),"LANG":"C.UTF-8",
                                "FREEHAND_SESSION":str(s)},capture_output=True,timeout=25)
        (root/"stdout.txt").write_bytes(proc.stdout)
        (root/"stderr.txt").write_bytes(proc.stderr)
        (root/"provider-observed.json").write_text(json.dumps(provider.requests,indent=2))
        assert proc.returncode==0,(arm,proc.returncode,proc.stderr.decode()[-1500:])
        meta=json.loads((s/".state/meta.json").read_bytes())
        assert meta["status"]=="done",meta["status"]
        assert meta["finish_summary"]=="Fixture value: 37."
        assert len(provider.requests)==2
        tr=Reader(root/".session.trace")
        assert sorted(tr.requests)==[1,2]
        for n in tr.requests:
            assert tr.check(n) and tr.body(n)==provider.requests[n-1]
        assert provider.requests[0]["tools"][0]["function"]["name"]=="bash"
        assert all(r["model"]==GLM_MODEL for r in provider.requests)
        final={"arm":arm,"native_requests":len(tr.requests),"provider_requests":len(provider.requests),
               "native_final":meta["finish_summary"],"model_calls":meta["model_calls"],
               "bash_calls":meta["bash_calls"],"reasoning_history_preserved":True,
               "input_tokens_mock":meta["input_tokens"],"output_tokens_mock":meta["output_tokens"]}
        if arm=="relay":
            turns={}
            for d in custody.iterdir():
                raw=(d/"provider-request.json").read_bytes()
                assert raw==(d/"native-request.json").read_bytes()
                terminal=json.loads((d/"wire-terminal.json").read_bytes())
                response=(d/"provider-response.sse").read_bytes()
                assert terminal["response_sha256"]==digest(response)
                assert terminal["bytes"]==len(response)
                assert terminal["stream_done"] and terminal["downstream_delivery"]=="WRITTEN"
                assert not terminal["truncated"]
                turns[digest(raw)]=d
            assert len(turns)==2
            assert all(digest(json.dumps(tr.body(n)).encode()) in turns for n in tr.requests)
            assert len(recorder.calls)==2
            assert [c["finish"] for c in recorder.calls]==["tool_calls","stop"]
            f,=custody.glob("*/provider-final.json")
            assert json.loads(f.read_bytes())["final_content"]==meta["finish_summary"]
            final.update(wire_requests=2,exact_native_wire_matches=2,complete_streams=2,
                         provider_final_matches=True,context_projections=len(recorder.context_events))
            (root/"calls.json").write_text(json.dumps(recorder.calls,indent=2))
        return final

result={"kind":"offline scripted fixture, no real model calls","upstream":head(UP),
        "relay":head(H),"arms":[run("direct"),run("relay")]}
assert result["arms"][0]["native_final"]==result["arms"][1]["native_final"]
(O/"report.json").write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps(result,indent=2))
