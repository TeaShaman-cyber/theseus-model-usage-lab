"""Read-only normalization of this fixed cohort's locally retained final receipts."""
import hashlib
import json
from pathlib import Path

from run_one import PLAN_SHA, schema_valid

ROOT = Path(__file__).resolve().parent


def digest(b):
    return hashlib.sha256(b).hexdigest()


def normalize():
    raw_plan = (ROOT / "plan.json").read_bytes()
    if digest(raw_plan) != PLAN_SHA:
        raise ValueError("plan mismatch")
    plan = json.loads(raw_plan)
    raw_cases = (ROOT / "cases.json").read_bytes()
    if digest(raw_cases) != plan["cases_sha256"]:
        raise ValueError("case manifest mismatch")
    cases = json.loads(raw_cases)
    pins, observations = [], []
    for req in plan["requests"]:
        case = cases[req["case"]]
        pin = {k: req[k] for k in ("id", "case", "arm", "profile", "prompt_sha256", "source_sha256")}
        if digest(case["source"].encode()) != pin["source_sha256"]:
            raise ValueError("source mismatch")
        if digest(req["wire"]["messages"][0]["content"].encode()) != pin["prompt_sha256"]:
            raise ValueError("prompt mismatch")
        raw = json.dumps(req["wire"], ensure_ascii=False, separators=(",", ":")).encode()
        if digest(raw) != req["wire_sha256"]:
            raise ValueError("wire mismatch")
        admission = json.loads((ROOT / (pin["id"] + ".admission.json")).read_text())
        expected = {"id": pin["id"], "wire_sha256": req["wire_sha256"],
                    "plan_sha256": PLAN_SHA, "status": "ADMITTED_ONCE"}
        if admission != expected:
            raise ValueError("admission mismatch")
        row = json.loads((ROOT / (pin["id"] + ".result.json")).read_text())
        if any(row[k] != req[k] for k in ("id", "prompt_sha256", "source_sha256", "wire_sha256")):
            raise ValueError("result identity mismatch")
        if not (row["status"] == "COMPLETE" and row["complete"] is True and row["http"] == 200
                and row["finish_reason"] == "stop" and row["schema_valid"] is True
                and schema_valid(row["final_content"])):
            raise ValueError("this completed-cohort analysis requires complete responses")
        if digest(row["final_content"].encode()) != row["final_sha256"]:
            raise ValueError("final answer mismatch")
        u = row["usage"]
        metrics = {k: u.get(k) for k in ("prompt_tokens", "completion_tokens", "total_tokens")}
        metrics["reasoning_tokens"] = u.get("completion_tokens_details", {}).get("reasoning_tokens")
        pins.append(pin)
        observations.append({**{k: pin[k] for k in ("id", "prompt_sha256", "source_sha256")},
                             "status": row["status"], "usage": metrics, "seconds": row["seconds"]})
    return {"plan": pins, "observations": observations}


if __name__ == "__main__":
    print(json.dumps(normalize(), ensure_ascii=False, sort_keys=True, indent=2))
