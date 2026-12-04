"""One fixed no-tool historical observation; no retry or remote persistence."""
import hashlib
import http.client
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parent
PLAN_SHA = "44e6669975959cc699be332d7e2f309859541cc52bb17b472ecc0c711b8e490a"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def save_new(path, obj):
    with path.open("x") as handle:
        json.dump(obj, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def schema_valid(content):
    try:
        q = json.loads(content)
    except (ValueError, TypeError):
        return False
    return (isinstance(q, dict) and set(q) == {"findings", "assessment"}
            and isinstance(q["assessment"], str) and isinstance(q["findings"], list)
            and all(isinstance(f, dict) and set(f) ==
                    {"file", "line", "kind", "claim", "evidence", "qa_known"}
                    and type(f["line"]) is int and type(f["qa_known"]) is bool
                    and all(isinstance(f[k], str) for k in ("file", "kind", "claim", "evidence"))
                    for f in q["findings"]))


def known_cost(data):
    values = []
    for obj in (data, data.get("usage") or {}):
        for key in ("cost", "total_cost", "estimated_cost"):
            value = obj.get(key)
            if value is not None and type(value) in (str, int, float):
                try:
                    values.append(float(value))
                except ValueError:
                    pass
    return max(values) if values else None


def call(pin, raw):
    result = {k: pin[k] for k in ("id", "prompt_sha256", "source_sha256", "wire_sha256")}
    result.update(http=None, complete=False, known_cost=None, schema_valid=False, usage=None)
    start = time.monotonic()
    conn = http.client.HTTPSConnection("nvidi-nim.int.exe.xyz", timeout=120)
    try:
        conn.request("POST", "/v1/chat/completions", body=raw, headers={
            "Content-Type": "application/json", "Accept": "application/json"})
        response = conn.getresponse()
        result["http"] = response.status
        body = response.read(32 * 1024 * 1024 + 1)
        result.update(response_bytes=len(body), response_sha256=digest(body))
        if response.status != 200 or len(body) > 32 * 1024 * 1024:
            raise ValueError("provider response not accepted")
        data = json.loads(body)
        result.update(returned_model=data.get("model"), usage=data.get("usage"),
                      known_cost=known_cost(data))
        choices = data["choices"]
        if len(choices) != 1:
            raise ValueError("choice count")
        choice = choices[0]
        message = choice["message"]
        final = message.get("content")
        result.update(finish_reason=choice.get("finish_reason"), final_content=final)
        result["complete"] = (choice.get("finish_reason") == "stop" and
                              isinstance(final, str) and bool(final.strip()) and
                              not message.get("tool_calls"))
        result["schema_valid"] = schema_valid(final)
        if isinstance(final, str):
            result["final_sha256"] = digest(final.encode())
    except (OSError, ValueError, TypeError, KeyError, http.client.HTTPException) as exc:
        result["error"] = type(exc).__name__
    finally:
        conn.close()
        result["seconds"] = round(time.monotonic() - start, 3)
    result["status"] = "COMPLETE" if result["complete"] else "INCOMPLETE"
    return result


def main():
    raw_plan = (ROOT / "plan.json").read_bytes()
    if digest(raw_plan) != PLAN_SHA:
        raise ValueError("plan identity mismatch")
    plan = json.loads(raw_plan)
    if digest((ROOT / "cases.json").read_bytes()) != plan["cases_sha256"]:
        raise ValueError("case identity mismatch")
    rows = plan["requests"]
    i = int(sys.argv[1])
    if not 0 <= i < len(rows):
        raise ValueError("slot outside frozen plan")
    for previous in rows[:i]:
        receipt = json.loads((ROOT / (previous["id"] + ".result.json")).read_text())
        if not receipt["complete"] or (receipt["known_cost"] or 0) > 0:
            raise ValueError("prior terminal stop")
        if receipt["wire_sha256"] != previous["wire_sha256"]:
            raise ValueError("prior identity mismatch")
    pin = rows[i]
    wire = pin["wire"]
    if (wire["model"] != "nvidia/nemotron-3.5-super-vl-120b-a12b"
            or wire["max_tokens"] != 131072 or wire["reasoning_effort"] != "high"
            or "tools" in wire or wire["stream"] is not False):
        raise ValueError("profile mismatch")
    raw = json.dumps(wire, ensure_ascii=False, separators=(",", ":")).encode()
    if digest(raw) != pin["wire_sha256"]:
        raise ValueError("wire identity mismatch")
    if digest(wire["messages"][0]["content"].encode()) != pin["prompt_sha256"]:
        raise ValueError("prompt identity mismatch")
    admission = ROOT / (pin["id"] + ".admission.json")
    result_path = ROOT / (pin["id"] + ".result.json")
    if result_path.exists():
        raise FileExistsError("already recorded")
    save_new(admission, {"id": pin["id"], "wire_sha256": pin["wire_sha256"],
                         "plan_sha256": PLAN_SHA, "status": "ADMITTED_ONCE"})
    result = call(pin, raw)
    save_new(result_path, result)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
