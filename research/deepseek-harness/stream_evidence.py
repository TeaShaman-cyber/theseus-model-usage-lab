"""Project a bounded OpenAI-compatible SSE response to metadata, not content."""
FINISH_REASONS = {"stop", "tool_calls", "length", "content_filter"}


def count_usage(value):
    return {k: v for k, v in value.items()
            if k in {"prompt_tokens", "completion_tokens", "total_tokens"}
            and type(v) is int and v >= 0}


class StreamEvidence:
    def __init__(self, row):
        self.row = row
        self.done = False
        self.proposed = {}
        row.update(stream_done=False, output_chars=0, reasoning_chars=0)

    def observe(self, event):
        for choice in event.get("choices", []):
            self.observe_choice(choice)
        usage = event.get("usage")
        if isinstance(usage, dict):
            self.row["usage"] = count_usage(usage)
            details = usage.get("completion_tokens_details") or {}
            reasoning = details.get("reasoning_tokens") if isinstance(details, dict) else None
            if type(reasoning) is int and reasoning >= 0:
                self.row["reasoning_tokens"] = reasoning

    def observe_choice(self, choice):
        delta = choice.get("delta") or {}
        reasoning = delta.get("reasoning_content") or delta.get("reasoning")
        if isinstance(reasoning, str) and reasoning:
            self.row["reasoning_present"] = True
            self.row["reasoning_chars"] += len(reasoning)
        content = delta.get("content")
        if isinstance(content, str):
            self.row["output_chars"] += len(content)
        finish = choice.get("finish_reason")
        if finish:
            self.row["finish"] = finish if finish in FINISH_REASONS else "unknown"
        for call in delta.get("tool_calls", []):
            key = (choice.get("index", 0), call["index"])
            item = self.proposed.setdefault(key, ["", ""])
            item[0] += call.get("id") or ""
            item[1] += (call.get("function") or {}).get("name") or ""

    def outcome(self):
        if self.row.get("transport_error_class") == "TimeoutError":
            return "timeout"
        if self.row.get("transport_error"):
            return "transport_error"
        if self.row.get("http") not in (None, 200):
            return "http_error"
        if not self.done:
            return "incomplete_stream"
        if self.row.get("finish") == "length":
            return "budget_exhausted"
        return self.row.get("finish") or "unknown"

    def finish(self, start, end):
        self.row["stream_done"] = self.done
        self.row["outcome"] = self.outcome()
        return {**self.row, "start": start, "end": end,
                "proposed": [tuple(v) for v in self.proposed.values()]}
