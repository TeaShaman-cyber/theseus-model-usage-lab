"""Offline recovery of a captured review turn; no dispatch or QA authority.

The caller supplies the pinned source snapshot and selected turn receipt.
A recovered review is structurally/evidentially qualified, not semantically
adjudicated. No input file is modified.
"""
import hashlib
import io
import json

from diff_evidence import delivered_diff_lines
from live import unique_fields
from repository_final import evaluate_final
from repository_review import observed_reads
from response_journal import final_content
from stream_evidence import StreamEvidence, read_sse
from wire_debug import MAX_RESPONSE

def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify_capture(receipt, wire, raw, terminal_bytes):
    """Verify recorded byte identity, not semantic correctness."""
    for key, data in (("request_sha256", wire), ("response_sha256", raw),
                      ("terminal_sha256", terminal_bytes)):
        if not isinstance(data, bytes) or digest(data) != receipt.get(key):
            raise ValueError("unverified " + key)
    terminal = json.loads(terminal_bytes, object_pairs_hook=unique_fields)
    if terminal.get("response_sha256") != digest(raw) or terminal.get("bytes") != len(raw):
        raise ValueError("terminal capture mismatch")
    if receipt.get("response_bytes") != len(raw):
        raise ValueError("receipt capture mismatch")
    for key in ("http", "finish", "stream_done", "truncated",
                "downstream_delivery", "transport_error_class"):
        if key not in terminal or terminal[key] != receipt.get(key):
            raise ValueError("receipt/terminal disagreement: " + key)
    return terminal


def recover_turn(receipt, wire, raw, terminal_bytes, *, sources, targets, root, diff_path=None):
    """Classify one verified selected turn without model dispatch."""
    terminal = verify_capture(receipt, wire, raw, terminal_bytes)
    result = {
        "disposition": "NO_FINAL_LOCAL",
        "request_sha256": receipt["request_sha256"],
        "response_sha256": receipt["response_sha256"],
        "terminal_sha256": receipt["terminal_sha256"],
        "finish": terminal["finish"], "stream_done": terminal["stream_done"],
        "downstream_delivery": terminal["downstream_delivery"],
        "transport_error_class": terminal["transport_error_class"],
        "semantic_adjudication": "PENDING",
        "review": None, "original_final": None, "normalization": None,
        "diagnostic": None,
    }
    if terminal["transport_error_class"] == "ToolPolicyError":
        result["disposition"] = "POLICY_BLOCKED"
        return result
    if (terminal["http"] != 200 or terminal["finish"] != "stop"
            or terminal["stream_done"] is not True
            or terminal["truncated"] is not False
            or terminal.get("capture_status") != "SAVED"):
        return result
    request = json.loads(wire, object_pairs_hook=unique_fields)
    messages = request["messages"]
    evidence = StreamEvidence({})
    events = [event for _, event in read_sse(
        io.BytesIO(raw), evidence, max_stream=MAX_RESPONSE, max_line=MAX_RESPONSE
    ) if event is not None]
    if not evidence.done or evidence.row.get("finish") != "stop" or evidence.proposed:
        raise ValueError("captured stream not a complete final")
    answer = final_content(events, limit=MAX_RESPONSE)
    if digest(answer.encode()) != receipt.get("final_sha256"):
        raise ValueError("final hash mismatch")
    if not isinstance(messages, list) or not all(isinstance(m, dict) for m in messages):
        raise ValueError("invalid message history")
    delivered = observed_reads(messages, sources, root=root)
    if diff_path is not None:
        direct_count = sum(len(delivered.get(p, ())) for p in targets)
        diff = delivered_diff_lines(sources, diff_path, delivered.get(diff_path, set()))
        result.update(direct_target_lines_observed=direct_count,
                      diff_target_lines_observed=sum(len(diff.get(p, ())) for p in targets),
                      diff_source=diff_path,
                      diff_sha256=digest(sources[diff_path].encode()))
        for path, lines in diff.items():
            delivered.setdefault(path, set()).update(lines)
    assessment = evaluate_final(answer, sources, targets, delivered)
    result.update(original_final=answer, final_sha256=digest(answer.encode()),
                  normalization=assessment["normalization"],
                  diagnostic=assessment["diagnostic"],
                  disposition="RECOVERED_TEXT_NEEDS_REPAIR",
                  target_lines_observed=sum(len(delivered.get(p, ())) for p in targets),
                  target_lines_total=sum(len(sources[p].splitlines()) for p in targets))
    review = assessment["review"]
    if review is None:
        return result
    missing = [{"path": row["path"], "line": row["line"]}
               for row in review["findings"]
               if row["line"] not in delivered.get(row["path"], ())]
    if missing:
        result.update(diagnostic="finding evidence not delivered",
                      undelivered_anchors=missing)
        return result
    result.update(disposition="RECOVERED_REVIEW", review=review)
    return result


def recover_run(receipt, load_turn, *, sources, targets, root, diff_path=None):
    """Read-only disposition of a run; load_turn is a trusted bounded loader."""
    turns = receipt["turns"]
    if not isinstance(turns, list) or not turns:
        raise ValueError("missing turns")
    ids = [row["id"] for row in turns]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate turn identity")
    original = receipt.get("final_text")
    if original:
        if not isinstance(original, str):
            raise ValueError("invalid original final")
        candidates = [i for i, t in enumerate(turns)
                      if t.get("final_sha256") == digest(original.encode())]
        if len(candidates) != 1:
            raise ValueError("ambiguous or missing original final identity")
        selected = candidates[0]
    else:
        selected = len(turns) - 1
    errors = []
    result = None
    for i, turn in enumerate(turns):
        data = load_turn(turn["id"])
        terminal = verify_capture(turn, *data)
        if terminal["transport_error_class"]:
            errors.append({"turn": turn["id"], "class": terminal["transport_error_class"]})
        if i == selected:
            result = recover_turn(turn, *data, sources=sources, targets=targets, root=root, diff_path=diff_path)
    if original and result["original_final"] != original:
        raise ValueError("original final content mismatch")
    if result["disposition"] == "NO_FINAL_LOCAL" and any(
            row["class"] == "ToolPolicyError" for row in errors):
        result["disposition"] = "POLICY_BLOCKED"
    result.update(original_status=receipt["status"], selected_turn=ids[selected],
                  subsequent_turns=len(turns)-selected-1, turns_verified=len(turns),
                  transport_errors=errors, continuation_allowed=False,
                  review_complete=False, billing_status="NOT_RECONCILED")
    return result
