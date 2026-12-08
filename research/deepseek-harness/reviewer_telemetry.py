"""Metadata-only OTLP bridge for fixed synthetic/public reviewer fixtures."""
from collections import Counter
import hashlib
import json
import os
import secrets
import subprocess
import tempfile
import threading
import time
import urllib.request

ENDPOINTS = {
    "grafana": ("https://dreaming-grafana-otlp-v2.int.exe.xyz/otlp/v1/traces", {}),
    "langfuse": ("https://reviewer-langfuse.int.exe.xyz/api/public/otel/v1/traces",
                 {"x-langfuse-ingestion-version": "4"}),
}
TOOLS = {"read", "grep", "bash", "glob", "mcp__evidence__catalog",
         "mcp__evidence__search", "mcp__evidence__read", "mcp__evidence__impact"}
FINISH = {"stop", "tool_calls", "length", "content_filter"}
OUTCOMES = FINISH | {"budget_exhausted", "timeout", "transport_error", "http_error",
                     "incomplete_stream", "unknown"}
OPERATION = "gen_ai.operation.name"
TOOL_PREFIX = "tool."
REVIEWER_PREFIX = "reviewer."
KNOWN_PROVIDERS = {"bothub", "deepinfra", "nanogpt"}
KNOWN_MODELS = {
    "deepseek-v4.1-flash-1017",
    "deepseek-ai/DeepSeek-V4.1-Flash-1017",
    "deepseek/deepseek-v4.1-flash-1017:thinking",
    "z-ai/glm-5.4:thinking",
    "xiaomi/mimo-v2.6-pro",
    "moonshotai/kimi-k2.7-code",
}


def evaluate(facts):
    return {"completion_integrity": int(facts["completed"]),
            "tool_call_integrity": int(facts["correlated"])}


def attributes(values):
    return [{"key": k, "value": {"intValue": str(v)} if type(v) is int else
             {"boolValue": v} if type(v) is bool else {"stringValue": v}}
            for k, v in values.items()]


class SpanTree:
    def __init__(self, scope):
        self.scope = scope
        self.trace_id = secrets.token_hex(16)
        self.root = secrets.token_hex(8)
        self.spans = []

    def call_key(self, cid):
        return hashlib.sha256((self.trace_id + ":" + str(cid)).encode()).hexdigest()[:24]

    def add(self, name, typ, a, b, attrs, ok=True, *, root=False):
        row = {"traceId": self.trace_id,
               "spanId": self.root if root else secrets.token_hex(8),
               "name": name, "kind": 1, "startTimeUnixNano": str(a),
               "endTimeUnixNano": str(max(a, b)),
               "attributes": attributes({"langfuse.observation.type": typ,
                                          "evidence.scope": self.scope, **attrs}),
               "status": {"code": 1 if ok else 2}}
        if root:
            self.spans.insert(0, row)
        else:
            row["parentSpanId"] = self.root
            self.spans.append(row)

    def payload(self, release):
        return {"resourceSpans": [{"resource": {"attributes": attributes({
            "service.name": "theseus-deepseek-reviewer", "service.version": release,
            "deployment.environment.name": "reviewer-lab"})}, "scopeSpans": [
            {"scope": {"name": "theseus.reviewer"}, "spans": self.spans}]}]}


def ordered_tools(events):
    pending = set()
    for _, event in events:
        cid = event.get("callId")
        if event["type"] == "tool_call":
            pending.add(cid)
        elif event["type"] == "tool_result":
            if cid not in pending:
                return False
            pending.remove(cid)
    return not pending


def tool_facts(events, calls):
    requested = Counter((cid, name) for c in calls for cid, name in c["proposed"])
    observed = Counter((e.get("callId"), e.get("tool")) for _, e in events if e["type"] == "tool_call")
    results = Counter(e.get("callId") for _, e in events if e["type"] == "tool_result")
    ids = Counter(cid for cid, _ in requested)
    unique = (all(n == 1 for n in requested.values())
              and all(n == 1 for n in observed.values())
              and all(n == 1 for n in ids.values())
              and all(isinstance(cid, str) and cid for cid in ids))
    correlated = (unique and ordered_tools(events) and requested == observed
                  and results == Counter(cid for cid, _ in observed))
    return {"correlated": correlated, "tool_requested": sum(requested.values()),
            "tool_observed": sum(observed.values()), "tool_results": sum(results.values())}


def native_completed(events, exit_code, validated):
    if not validated or exit_code != 0 or len(events) < 2:
        return False
    first, final = events[0][1], events[-1][1]
    return bool(first.get("type") == "session" and final.get("type") == "final"
                and first.get("sessionId") and first.get("sessionId") == final.get("sessionId")
                and (final.get("reason") or {}).get("kind") == "completed")


def call_outcome(call):
    value = call.get("outcome", call.get("finish"))
    return value if value in OUTCOMES else "unknown"


def generation(tree, call, mock):
    finish = call.get("finish")
    outcome = call_outcome(call)
    usage = call.get("usage")
    provider = call.get("provider", "bothub")
    model = call.get("model", "deepseek-v4.1-flash-1017")
    attrs = {OPERATION: "chat", "gen_ai.provider.name": "mock" if mock else (provider if provider in KNOWN_PROVIDERS else "unknown"),
             "gen_ai.request.model": model if model in KNOWN_MODELS else "unknown",
             "reviewer.finish": finish if finish in FINISH else "unknown",
             "reviewer.outcome": outcome, "reviewer.mock": mock,
             "reviewer.usage_known": isinstance(usage, dict) and bool(usage),
             "reviewer.proposed_count": len(call["proposed"]),
             "reviewer.proposed_keys": json.dumps([tree.call_key(cid) for cid, _ in call["proposed"]])}
    attrs.update(generation_metrics(call, usage))
    tree.add("reviewer.model", "generation", call["start"], call["end"], attrs,
             outcome in {"stop", "tool_calls"})


def generation_metrics(call, usage):
    attrs = {}
    for src, dst in (("prompt_tokens", "input"), ("completion_tokens", "output")):
        if type((usage or {}).get(src)) is int:
            attrs["gen_ai.usage." + dst + "_tokens"] = usage[src]
    for key in ("reasoning_tokens", "reasoning_chars", "output_chars", "max_tokens", "http",
                "request_index"):
        if type(call.get(key)) is int:
            attrs[REVIEWER_PREFIX + key] = call[key]
    for src, dst in (("cache_read_input_tokens", "cache_read_input_tokens"),
                     ("cache_creation_input_tokens", "cache_creation_input_tokens"),
                     ("cached_tokens", "cached_input_tokens"),
                     ("created_cache_tokens", "created_cache_tokens")):
        if type(call.get(src)) is int:
            attrs["gen_ai.usage." + dst] = call[src]
    if type(call.get("stream_done")) is bool:
        attrs["reviewer.stream_done"] = call["stream_done"]
    projection_error = call.get("context_projection_error_class")
    if projection_error in {"TypeError", "ValueError", "UnicodeError", "OSError", "KeyError"}:
        attrs["reviewer.context_projection_error_class"] = projection_error
    for key, allowed in (("capture_status", ("NOT_SAVED", "SAVED", "ERROR")),
                         ("downstream_delivery", ("NOT_STARTED", "ATTEMPTED", "WRITTEN", "FAILED"))):
        if call.get(key) in allowed:
            attrs[REVIEWER_PREFIX + key] = call[key]
    return attrs


def tool_outcome(event):
    if "[sandbox: file access denied under read-only mode]" in str(event.get("result", "")):
        return "denied"
    return "completed" if event.get("status") == "completed" else "error"


def add_tool(tree, cid, call, start, end, outcome):
    name = call.get("tool")
    name = name if name in TOOLS else "unknown"
    tree.add(TOOL_PREFIX + name, "tool", start, end, {
        OPERATION: "execute_tool", "gen_ai.tool.name": name,
        "reviewer.call_key": tree.call_key(cid),
        "reviewer.tool_outcome": outcome, "reviewer.timing": "ndjson_arrival"},
        outcome == "completed")


def project_tools(tree, events, end):
    pending = {}
    errors = 0
    for ts, event in events:
        cid = event.get("callId")
        if event["type"] == "tool_call":
            pending[cid] = (ts, event)
        elif event["type"] == "tool_result" and cid in pending:
            start, call = pending.pop(cid)
            outcome = tool_outcome(event)
            errors += int(outcome != "completed")
            add_tool(tree, cid, call, start, ts, outcome)
    for cid, (start, call) in pending.items():
        add_tool(tree, cid, call, start, end, "missing_result")
    return errors


def _validate_projection_scope(mode, scope):
    if mode not in {"keyless", "bounded", "direct"}:
        raise ValueError("unknown trace mode")
    if scope not in {"SYNTHETIC_FIXTURE", "PUBLICATION_SAFE"}:
        raise ValueError("unapproved trace scope")


def _projection_facts(events, calls, exit_code, validated, mode,
                      process_timeout, context_events):
    facts = tool_facts(events, calls)
    final_stop = bool(calls and call_outcome(calls[-1]) == "stop")
    completed = (bool(validated and final_stop) if mode == "direct"
                 else native_completed(events, exit_code, validated) and final_stop)
    outcomes = Counter(call_outcome(call) for call in calls)
    facts.update(
        completed=completed,
        model_calls=len(calls),
        context_projections=len(context_events),
        context_projection_errors=sum(
            bool(call.get("context_projection_error_class")) for call in calls),
        budget_exhausted=outcomes["budget_exhausted"],
        incomplete_streams=outcomes["incomplete_stream"],
        streams_not_done_observed=sum(call.get("stream_done") is False for call in calls),
        stream_done_unknown=sum(type(call.get("stream_done")) is not bool for call in calls),
        timeouts=outcomes["timeout"],
        transport_errors=outcomes["transport_error"] + outcomes["http_error"],
        usage_unknown=sum(not call.get("usage") for call in calls),
        process_timeout=bool(process_timeout),
    )
    failed = [attempt for call in calls for attempt in call.get("failed_attempts", [])]
    facts.update(
        physical_attempts=sum(call.get("transport_attempts", 1) for call in calls),
        transport_retries=sum(call.get("transport_retries", 0) for call in calls),
        retry_recovered_turns=sum(
            bool(call.get("transport_retries")) and call.get("downstream_delivery") == "WRITTEN"
            for call in calls),
        attempt_failures=len(failed),
        attempt_usage_unknown=sum(not attempt.get("usage") for attempt in failed),
    )
    return facts, completed


def _add_context_projection_spans(tree, context_events):
    for event in context_events:
        if event.get("name") == "context.request_projection":
            tree.add(event["name"], "span", event["start"], event["end"],
                     event["attributes"], True)


def _add_generation_spans(tree, calls, mock):
    for call in calls:
        generation(tree, call, mock)
        for attempt in call.get("failed_attempts", []):
            tree.add("reviewer.transport_attempt", "span", attempt["start"], attempt["end"],
                     {"reviewer.outcome": call_outcome(attempt),
                      "reviewer.usage_known": bool(attempt.get("usage")),
                      "reviewer.delivered": False}, False)


def _add_root_span(tree, facts, mode, start, end, completed, mock, source_sha):
    attrs = {
        OPERATION: "chat" if mode == "direct" else "invoke_agent",
        "reviewer.mock": mock,
        "langfuse.observation.output": json.dumps(facts, sort_keys=True),
        **{REVIEWER_PREFIX + key: value for key, value in facts.items()},
    }
    if source_sha:
        attrs["reviewer.source_sha256"] = source_sha
    tree.add(REVIEWER_PREFIX + mode, "chain" if mode == "direct" else "agent",
             start, end, attrs, completed and facts["correlated"], root=True)


def project(events, calls, start, end, exit_code, validated, release, *,
            mode="keyless", mock=True, scope="SYNTHETIC_FIXTURE", source_sha=None,
            process_timeout=False, context_events=()):
    _validate_projection_scope(mode, scope)
    tree = SpanTree(scope)
    facts, completed = _projection_facts(
        events, calls, exit_code, validated, mode, process_timeout, context_events)
    _add_context_projection_spans(tree, context_events)
    _add_generation_spans(tree, calls, mock)
    facts["tool_errors"] = project_tools(tree, events, end)
    _add_root_span(tree, facts, mode, start, end, completed, mock, source_sha)
    return tree.payload(release), facts


class Recorder:
    def __init__(self):
        self.events = []
        self.calls = []
        self.start = time.time_ns()
        self.exit_code = None
        self.process_timeout = False
        self.context_events = []
        self._previous_context_messages = []
        self._previous_context_history_sha256 = None

    def context_projection(self, row, messages, wire_request_bytes):
        """Record the exact request projection without retaining message content."""
        started = time.time_ns()
        encoded_messages = [
            json.dumps(message, ensure_ascii=False, separators=(",", ":")).encode()
            for message in messages
        ]
        fingerprints = [(hashlib.sha256(data).hexdigest(), len(data))
                        for data in encoded_messages]
        history = json.dumps(messages, ensure_ascii=False, separators=(",", ":")).encode()
        prefix_count = 0
        limit = min(len(self._previous_context_messages), len(fingerprints))
        while (prefix_count < limit
               and self._previous_context_messages[prefix_count] == fingerprints[prefix_count]):
            prefix_count += 1
        previous_count = len(self._previous_context_messages)
        if self._previous_context_history_sha256 is None:
            delta_kind = "initial"
        elif prefix_count == previous_count and len(fingerprints) >= previous_count:
            delta_kind = "append_only"
        elif prefix_count == len(fingerprints) and len(fingerprints) < previous_count:
            delta_kind = "suffix_removed"
        else:
            delta_kind = "prefix_changed"
        provider = row.get("provider")
        model = row.get("model")
        attrs = {
            "gen_ai.provider.name": provider if provider in KNOWN_PROVIDERS else "unknown",
            "gen_ai.request.model": model if model in KNOWN_MODELS else "unknown",
            "reviewer.request_index": row.get("request_index", 0),
            "reviewer.context.schema_version": 1,
            "reviewer.context.message_count": len(messages),
            "reviewer.context.canonical_messages_bytes": len(history),
            "reviewer.context.wire_request_bytes": wire_request_bytes,
            "reviewer.context.history_sha256": hashlib.sha256(history).hexdigest(),
            "reviewer.context.previous_history_sha256": self._previous_context_history_sha256 or "none",
            "reviewer.context.common_prefix_message_count": prefix_count,
            "reviewer.context.common_prefix_message_bytes": sum(
                length for _, length in fingerprints[:prefix_count]),
            "reviewer.context.changed_suffix_message_count": len(fingerprints) - prefix_count,
            "reviewer.context.removed_suffix_message_count": previous_count - prefix_count,
            "reviewer.context.projection_delta": delta_kind,
            "reviewer.context.max_tokens": row.get("max_tokens", 0),
            "reviewer.context.tool_count": len(row.get("tools", [])),
        }
        self.context_events.append({"name": "context.request_projection",
                                    "start": started, "end": time.time_ns(),
                                    "attributes": attrs})
        self._previous_context_messages = fingerprints
        self._previous_context_history_sha256 = attrs["reviewer.context.history_sha256"]

    def model(self, start, end, body, delta, finish, usage):
        self.calls.append({"start": start, "end": end, "model": body.get("model"),
                           "finish": finish, "usage": usage,
                           "proposed": [(x["id"], x["function"]["name"]) for x in delta.get("tool_calls", [])]})

    def run(self, args, *, cwd, env, timeout):
        lines = []
        with tempfile.TemporaryFile(mode="w+t") as err:
            with subprocess.Popen(args, cwd=cwd, env=env, stdout=subprocess.PIPE,
                                  stderr=err, text=True) as proc:
                def read():
                    for line in proc.stdout:
                        lines.append(line)
                        try:
                            self.events.append((time.time_ns(), json.loads(line)))
                        except ValueError:
                            pass
                reader = threading.Thread(target=read, daemon=True)
                reader.start()
                try:
                    proc.wait(timeout=timeout)
                except subprocess.TimeoutExpired:
                    self.process_timeout = True
                    proc.kill()
                    proc.wait()
                    raise
                finally:
                    self.exit_code = proc.returncode
                    reader.join(timeout=3)
                err.seek(0)
                return subprocess.CompletedProcess(args, proc.returncode, "".join(lines), err.read())


def export(payload):
    result = {}
    for name, (url, headers) in ENDPOINTS.items():
        try:
            req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                         headers={"Content-Type": "application/json", **headers}, method="POST")
            with urllib.request.urlopen(req, timeout=8) as response:
                result[name] = response.status
                if name == "grafana":
                    partial = json.loads(response.read(4096)).get("partialSuccess", {})
                    if int(partial.get("rejectedSpans", 0)):
                        result[name] = "PARTIAL"
        except (OSError, ValueError) as exc:
            result[name] = type(exc).__name__
    return result

def optional_recorder():
    return Recorder() if os.environ.get("THESEUS_REVIEWER_TRACE") == "1" else None


def finish_attempt(recorder, row, *, mode, mock=False, scope="PUBLICATION_SAFE"):
    """Observability is advisory; the caller owns the local review receipt."""
    if recorder is None:
        return None
    context_receipt = [
        {"name": event["name"], "start": event["start"], "end": event["end"],
         "attributes": dict(event["attributes"])}
        for event in recorder.context_events
    ]
    try:
        release = subprocess.check_output(
            ["git", "-C", os.path.dirname(__file__), "rev-parse", "HEAD"], text=True).strip()
        payload, facts = project(
            recorder.events, recorder.calls, recorder.start, time.time_ns(),
            recorder.exit_code, row["status"] == "COMPLETED", release,
            mode=mode, mock=mock, scope=scope, source_sha=row.get("source_sha256"),
            process_timeout=recorder.process_timeout, context_events=recorder.context_events)
        return {"trace_id": payload["resourceSpans"][0]["scopeSpans"][0]["spans"][0]["traceId"],
                "facts": facts, "scores": evaluate(facts),
                "context_projections": context_receipt, "export": export(payload)}
    except Exception as exc:
        # Never turn an exporter failure into a review result or a model retry.
        return {"export_error": type(exc).__name__, "context_projections": context_receipt}
