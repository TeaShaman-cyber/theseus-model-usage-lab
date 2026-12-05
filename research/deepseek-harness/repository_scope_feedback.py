"""Return an ordinary native denial without dispatching an excluded operation.

Only scope-denied read/grep/glob proposals are projected to an unavailable
reserved path. Preserve original provider proposals and restore their exact
arguments in model-facing history after a correlated native denial. Other
protocol errors remain fatal. Strict relay validation still checks every
delivered proposal, including the projection.
"""
from copy import deepcopy
import json
import os
from pathlib import Path

from live import ToolPolicyError, unique_fields
from native_comparison import collect_proposals

DENIED_PATH = ".theseus-review-scope-unavailable"
DENIAL_TEXT = "This evidence is not available in the assigned repository."


class ScopeFeedback:
    def __init__(self, root):
        self.root = Path(root).resolve(strict=True)
        self.records = {}
        self.acknowledged = set()
        self.check_reserved_path()

    def check_reserved_path(self):
        if os.path.lexists(self.root / DENIED_PATH):
            raise ValueError("reserved denial path exists")

    def project(self, buffered, events):
        from repository_relay import TOOLS, allowed_path, validate_proposals
        self.check_reserved_path()
        keys = dict.fromkeys(
            (choice.get("index", 0), call["index"])
            for event in events for choice in event.get("choices", [])
            for call in ((choice.get("delta") or {}).get("tool_calls") or [])
        )
        proposals = list(collect_proposals(events))
        if len(keys) != len(proposals):
            raise ToolPolicyError("repository_tool_identity")
        seen = set()
        denied = {}
        for key, (name, raw, cid) in zip(keys, proposals):
            if name not in TOOLS or not cid or cid in seen or cid in self.records:
                raise ToolPolicyError("repository_tool_identity")
            seen.add(cid)
            args = json.loads(raw, object_pairs_hook=unique_fields)
            if not isinstance(args, dict):
                raise ToolPolicyError("repository_tool_arguments")
            field = "file_path" if name == "read" else "path"
            path = args.get(field, "." if name != "read" else None)
            if not isinstance(path, str) or not path:
                raise ToolPolicyError("repository_tool_path")
            if not allowed_path(path, self.root):
                replacement = {field: DENIED_PATH}
                if name != "read":
                    replacement["pattern"] = "__theseus_scope_unavailable__"
                denied[key] = {"id":cid,"name":name,"original_arguments":raw,
                               "native_arguments":replacement}
        if not denied:
            validate_proposals(events, self.root)
            return buffered, events, []
        changed = deepcopy(events)
        first = set()
        for event in changed:
            for choice in event.get("choices", []):
                for call in ((choice.get("delta") or {}).get("tool_calls") or []):
                    key = (choice.get("index", 0), call["index"])
                    if key not in denied:
                        continue
                    fn = call.setdefault("function", {})
                    if key not in first:
                        fn["arguments"] = json.dumps(denied[key]["native_arguments"])
                        first.add(key)
                    else:
                        fn.pop("arguments", None)
        validate_proposals(changed, self.root)
        delivered = []
        i = 0
        for line in buffered:
            if line.startswith(b"data: ") and line.strip() != b"data: [DONE]":
                if i >= len(events) or json.loads(line[6:]) != events[i]:
                    raise ToolPolicyError("scope_projection_event_mismatch")
                if changed[i] != events[i]:
                    line = b"data: " + json.dumps(changed[i], separators=(",", ":")).encode() + b"\n"
                i += 1
            delivered.append(line)
        if i != len(events):
            raise ToolPolicyError("scope_projection_event_mismatch")
        records = list(denied.values())
        self.records.update((r["id"], r) for r in records)
        return delivered, changed, records

    def restore(self, messages):
        if not self.records:
            return messages
        restored = deepcopy(messages)
        calls, results = {}, {}
        for i, message in enumerate(restored):
            if message.get("role") == "assistant":
                for call in message.get("tool_calls") or []:
                    cid = call.get("id")
                    if cid not in self.records:
                        continue
                    if cid in calls:
                        raise ToolPolicyError("scope_feedback_duplicate_call")
                    calls[cid] = (i, call.get("function") or {})
            elif message.get("role") == "tool":
                cid = message.get("tool_call_id")
                if cid not in self.records:
                    continue
                if cid in results:
                    raise ToolPolicyError("scope_feedback_duplicate_result")
                results[cid] = (i, message.get("content"))
        acknowledged = set()
        for cid, record in self.records.items():
            if cid not in calls and cid not in results and cid in self.acknowledged:
                continue
            if cid not in calls or cid not in results:
                raise ToolPolicyError("scope_feedback_missing_denial")
            call_index, fn = calls[cid]
            result_index, content = results[cid]
            if (call_index >= result_index or fn.get("name") != record["name"]
                    or json.loads(fn.get("arguments",""),object_pairs_hook=unique_fields) != record["native_arguments"]
                    or DENIAL_TEXT not in json.dumps(content,ensure_ascii=False)):
                raise ToolPolicyError("scope_feedback_unverified_denial")
            fn["arguments"] = record["original_arguments"]
            acknowledged.add(cid)
        self.acknowledged.update(acknowledged)
        return restored
