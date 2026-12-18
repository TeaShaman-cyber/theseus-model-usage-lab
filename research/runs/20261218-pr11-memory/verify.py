"""Offline readback of public receipts, independent of provider credentials."""
from pathlib import Path
import json
import hashlib

ROOT = Path(__file__).resolve().parent
def read(name):
    return json.loads((ROOT / name).read_bytes())

def verify():
    plan = read("plan.json")
    results = read("results.json")
    issue = read("issue.json")
    assert hashlib.sha256((ROOT / "plan.json").read_bytes()).hexdigest() == "5b0b81d52c2c554ebb0fcf687a96ae23ca337380c08537d92d91b83021f2c6bd"
    tasks = plan["assignments"]
    assert tasks["C"].startswith(tasks["B"]) and tasks["B"].startswith(tasks["A"])
    assert issue["body"] not in tasks["A"] and issue["body"] in tasks["B"]
    assert len(plan["manifest"]) == 71
    for task in tasks.values():
        assert "test_path_outcome_records_malformed_return_instruction_reached" not in task
        assert "c117f2e7" not in task and "discussion_r4816771561" not in task
    seen = set()
    assert len(results) == 9
    for key, arm in plan["order"]:
        name = f"{key}-{arm}"
        r = results[name]
        assert r["billing_verified"] and r["cost_usd"] == 0
        assert r["prefix_verified"] and r["wire_verified"] and r["source_unchanged"]
        turns = r["turns"]
        assert len(turns) == r["request_count"] <= plan["max_requests"]
        assert all(t["billing"]["verified"] and t["http"] == 200 for t in turns)
        assert r["input"] == sum(t["billing"]["input_tokens"] for t in turns)
        assert r["output"] == sum(t["billing"]["output_tokens"] for t in turns)
        for t in turns:
            assert t["request_sha256"] not in seen
            seen.add(t["request_sha256"])
        if r["status"] == "COMPLETED":
            assert turns[-1]["finish"] == "stop" and r["native_final_matches"] and r["final"]
            assert len(r["batches"]) == len(turns)-1
        print(name, r["status"], r["input"], r["output"], r["quota_delta"], len(turns), sum(map(len,r["batches"])), r["history_with_reasoning"], r["strict"])
    print(len(seen), "distinct requests")

if __name__ == "__main__":
    verify()

def verify_followups():
    checks = read("audit.json")
    hashes = set()
    for label, file in [(".", "results.json"), ("budget","budget.json"), ("max_glm","max_glm.json")]:
        runs = read(file)
        assert set(checks[label]) == set(runs)
        for key, r in runs.items():
            a = checks[label][key]
            assert a["different"] == 0
            assert a["matched"] + a["blank_both"] == r["request_count"]-1
            f = a["tools"]
            assert f["correlated"] and f["tool_requested"] == f["tool_results"] == f["tool_observed"]
            assert r["quota_delta"] == r["input"]*(2 if key.startswith("glm") else 1)
            assert all(t["billing"]["verified"] and t["billing"]["cost"]=="0" for t in r["turns"])
            if label != ".":
                assert r["status"]=="COMPLETED" and r["native_final_matches"] and r["source_unchanged"]
                assert r["billing_verified"] and r["wire_verified"] and r["prefix_verified"]
            for t in r["turns"]:
                hashes.add(t["request_sha256"])
    print("All receipts reconciled,",len(hashes),"distinct payloads across all sessions")

if __name__ == "__main__":
    verify_followups()
