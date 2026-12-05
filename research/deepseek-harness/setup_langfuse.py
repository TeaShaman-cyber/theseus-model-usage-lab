"""Idempotently provision the reviewer project's deterministic keyless evaluator.
Run only from the isolated exe.dev reviewer VM; no keys or model connections.
"""
import json
import re
import sys
from pathlib import Path
import urllib.request
import urllib.error

BASE = "https://reviewer-langfuse.int.exe.xyz/api/public/v2/"
NAME = "theseus-reviewer-keyless-integrity-v1"
RULE = NAME + "-rule"
SOURCE = Path(__file__).with_name("langfuse-reviewer-evaluator.js")
MATCH_ANY = "any of"
FILTER = [
    {"type": "stringOptions", "column": column, "operator": MATCH_ANY, "value": [value]}
    for column, value in (("name", "reviewer.keyless"), ("type", "AGENT"),
                          ("environment", "reviewer-lab"))
]


def resource_url(resource, identifier):
    if resource not in ("evaluators", "evaluation-rules"):
        raise ValueError("unsupported resource")
    if not isinstance(identifier, str) or re.fullmatch(r"[a-z0-9]{20,40}", identifier) is None:
        raise ValueError("invalid resource identifier")
    return BASE + resource + "/" + identifier


def api(resource, body=None, *, identifier=None):
    if resource not in ("evaluators", "evaluation-rules"):
        raise ValueError("unsupported resource")
    url = BASE + resource if identifier is None else resource_url(resource, identifier)
    req = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"},
                                 method="GET" if body is None else "POST")
    with urllib.request.urlopen(req, timeout=15) as response:
        return json.load(response)


def named(path, name):
    page = api(path)
    if page.get("meta", {}).get("cursor"):
        raise ValueError("pagination requires explicit reconciliation")
    matches = [item for item in page["data"] if item.get("name") == name]
    if len(matches) > 1:
        raise ValueError("ambiguous existing definition")
    return matches[0] if matches else None


def rule_config(mode):
    if mode == "keyless":
        return RULE, FILTER
    if mode != "bounded":
        raise ValueError("unsupported evaluator scope")
    return "theseus-reviewer-bounded-integrity-v1-rule", [
        {"type": "stringOptions", "column": "name", "operator": MATCH_ANY,
         "value": ["reviewer.bounded", "reviewer.direct"]},
        {"type": "stringOptions", "column": "type", "operator": MATCH_ANY,
         "value": ["AGENT", "CHAIN"]},
        FILTER[-1],
    ]


def provision(mode="keyless"):
    rule_name, filters = rule_config(mode)
    wanted = {"name": NAME, "type": "code", "sourceCodeLanguage": "TYPESCRIPT",
              "sourceCode": SOURCE.read_text(),
              "description": "Metadata-only completion and tool lifecycle integrity; not review correctness."}
    current = named("evaluators", NAME)
    if current is None:
        current = api("evaluators", wanted)
    actual = api("evaluators", identifier=current["id"])
    if any(actual.get(k) != wanted[k] for k in ("name", "type", "sourceCodeLanguage", "sourceCode")):
        raise ValueError("evaluator drift; no automatic overwrite")
    rule = {"name": rule_name, "enabled": True, "sampling": 1, "filter": filters,
            "evaluatorAssignments": [{"evaluatorId": actual["id"]}]}
    current_rule = named("evaluation-rules", rule_name)
    if current_rule is None:
        current_rule = api("evaluation-rules", rule)
    verified = api("evaluation-rules", identifier=current_rule["id"])
    if not verified.get("enabled") or verified.get("filter") != filters or verified.get("sampling") != 1:
        raise ValueError("rule configuration drift")
    assignments = verified.get("evaluatorAssignments", [])
    if [a.get("evaluatorId") for a in assignments] != [actual["id"]]:
        raise ValueError("rule assignment drift")
    return {"evaluator_id": actual["id"], "rule_id": verified["id"], "type": actual["type"],
            "enabled": verified["enabled"]}


if __name__ == "__main__":
    try:
        print(json.dumps(provision(sys.argv[1] if len(sys.argv) > 1 else "keyless")))
    except urllib.error.HTTPError as exc:
        # Remote validation messages are bounded; do not dump credentials or response body.
        print("HTTP", exc.code)
        raise SystemExit(1) from None
