"""One-shot systemd lifecycle receipts; no model call or retry."""
import json
import os
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"deepseek-harness"))
from reviewer_telemetry import SpanTree, export
from wire_debug import WireDebug

BASE=Path.home()/".local/share/theseus-reviewer-live/nanogpt-dsh-mimo-pr259-final-repair-20261206"


def read_record(path):
    if not path.exists():
        return None
    return json.loads(path.read_bytes())


def receipt(stage, mode):
    record={"run_id":os.environ["THESEUS_RUN_ID"],"stage":stage,"mode":mode,
            "source_head":os.environ["THESEUS_SOURCE_HEAD"],"epoch_ns":time.time_ns(),
            "invocation_id":os.environ.get("INVOCATION_ID")}
    if stage=="exit":
        folder=BASE/mode
        review=read_record(folder/"experiment-receipt.json")
        telemetry=read_record(folder/"telemetry-receipt.json")
        turns=list((folder/"turns").glob("*/dispatch-reservation.json"))
        record.update(service_result=os.environ.get("SERVICE_RESULT"),
                      exit_code=os.environ.get("EXIT_CODE"),
                      exit_status=os.environ.get("EXIT_STATUS"),
                      review_status=review.get("status") if review else "UNKNOWN",
                      dispatch_reserved=bool(turns), reserved_turns=len(turns),
                      observed_bytes=sum(p.stat().st_size for p in (folder/"turns").glob("*/provider-response.sse")),
                      review_trace_id=telemetry.get("trace_id") if telemetry else None)
    return record


def emit(stage, mode):
    record=receipt(stage,mode)
    fd=os.open(BASE,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        debug=WireDebug(fd)
        debug.write_record(stage+".json",(json.dumps(record,sort_keys=True)+"\n").encode())
        tree=SpanTree("SYNTHETIC_FIXTURE" if mode=="mock" else "PUBLICATION_SAFE")
        attrs={"reviewer.run_id":record["run_id"],"reviewer.mock":mode=="mock",
               "reviewer.lifecycle":stage}
        if stage=="exit":
            attrs.update({"reviewer.service_result":record["service_result"] or "UNKNOWN",
                          "reviewer.review_status":record["review_status"],
                          "reviewer.dispatch_reserved":record["dispatch_reserved"],
                          "reviewer.observed_bytes":record["observed_bytes"]})
            if record["review_trace_id"]:
                attrs["reviewer.review_trace_id"]=record["review_trace_id"]
        now=record["epoch_ns"]
        ok=stage=="start" or (record["service_result"]=="success" and record["review_status"]=="COMPLETED")
        tree.add("reviewer.lifecycle."+stage,"span",now,now,attrs,ok,root=True)
        result={"trace_id":tree.trace_id,"export":export(tree.payload(record["source_head"]))}
        debug.write_record(stage+"-telemetry.json",(json.dumps(result,sort_keys=True)+"\n").encode())
    finally:
        os.close(fd)


if __name__=="__main__":
    if len(sys.argv)!=3 or sys.argv[1] not in ("start","exit") or sys.argv[2] not in ("mock","live"):
        raise SystemExit("usage: lifecycle.py start|exit mock|live")
    os.umask(0o077)
    emit(sys.argv[1],sys.argv[2])
