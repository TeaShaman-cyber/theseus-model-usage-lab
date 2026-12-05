"""Independently verify immutable request and observed terminal evidence. No dispatch."""
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent.parent/"deepseek-harness"))
from stream_evidence import StreamEvidence, read_sse
from response_journal import final_content

def sha(b): return hashlib.sha256(b).hexdigest()
def load(p): return json.loads(p.read_bytes())
def valid_schema(content):
    try: d=json.loads(content)
    except (ValueError,TypeError): return False
    return (isinstance(d,dict) and set(d)=={"findings","assessment"}
        and isinstance(d["findings"],list) and isinstance(d["assessment"],str)
        and all(isinstance(f,dict) and set(f)=={"file","line","kind","claim","evidence","qa_known"}
                and type(f["line"]) is int and type(f["qa_known"]) is bool
                and all(isinstance(f[k],str) for k in ("file","kind","claim","evidence"))
                for f in d["findings"]))

def verify(root):
    schedule=load(root/"schedule.json")["order"]
    rows=[]
    for s in schedule:
        slot=root/"slots"/s["id"]
        raw=(slot/"plan.json").read_bytes()
        assert sha(raw)==s["plan_sha256"]
        q=json.loads(raw)["request"]
        assert sha(json.dumps(q["wire"],ensure_ascii=False,separators=(",",":")).encode())==s["wire_sha256"]==q["wire_sha256"]
        assert sha(q["wire"]["messages"][0]["content"].encode())==q["prompt_sha256"]
        out={"id":s["id"],"state":"UNSTARTED"}
        admission=slot/"admission.json"
        if admission.exists():
            identity={k:s[k] for k in ("plan_sha256","wire_sha256")}
            assert load(admission)=={**identity,"status":"RESERVED_ONE_ATTEMPT"}
            out["state"]="RESERVED"
            dispatch=slot/"dispatch.json"
            if dispatch.exists():
                assert load(dispatch)=={**identity,"status":"ATTEMPT_ENTERED"}
                out["state"]="DISPATCHED"
            result=slot/"result.json"
            terminal=slot/"process-terminal.json"
            if terminal.exists():
                t=load(terminal);out["terminal"]=t
                out["state"]="TERMINAL_UNVERIFIED"
            if result.exists():
                d=load(result)
                for k in ("id","wire_sha256","prompt_sha256","source_sha256"):
                    assert d[k]==q[k]
                out.update(state="RESPONSE_UNVERIFIED",provider_status=d["status"],seconds=d.get("seconds"))
                capture=slot/"provider-response.sse.gz"
                if capture.exists():
                    zipped=capture.read_bytes(); decoded=gzip.decompress(zipped)
                    assert sha(zipped)==d["capture_sha256"] and sha(decoded)==d["response_sha256"]
                    assert len(decoded)<=32*1024*1024
                    # Pattern check is bounded hygiene, not a proof of absence of secrets.
                    assert not re.search(rb'(?:nvapi-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9_-]{20,}|Bearer [A-Za-z0-9._-]{20,})',decoded,re.I)
                if d.get("complete") and terminal.exists():
                    assert d["http"]==200 and dispatch.exists() and capture.exists()
                    assert t=={"exit_code":"exited","exit_status":"0","service_result":"success"}
                    replay={}; ev=StreamEvidence(replay)
                    events=[event for _,event in read_sse(io.BytesIO(decoded),ev,max_stream=32*1024*1024) if event is not None]
                    assert ev.done and not ev.proposed and replay["finish"]=="stop"
                    content=final_content(events)
                    assert content==d["final_content"] and sha(content.encode())==d["final_sha256"]
                    assert replay.get("usage")==d.get("usage")
                    assert valid_schema(content)==d["schema_valid"]
                    out.update(state="COMPLETE",schema_valid=d["schema_valid"],usage=d.get("usage"),
                               raw_bytes=len(decoded),gzip_bytes=len(zipped))
                    for key in ("reasoning_tokens","cost","estimated_cost"):
                        if key in d: out[key]=d[key]
                elif terminal.exists():
                    out["state"]="INCOMPLETE"
        else:
            assert not any((slot/p).exists() for p in ("dispatch.json","result.json","process-terminal.json","provider-response.sse.gz"))
        rows.append(out)
    return rows

if __name__=="__main__":
    root=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT
    print(json.dumps(verify(root),indent=2))
