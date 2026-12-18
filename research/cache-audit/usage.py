"""Audit provider usage without estimating missing telemetry."""

from copy import deepcopy
from dataclasses import dataclass
from typing import Any, Literal

Status = Literal["valid", "partial", "invalid"]
Paths = tuple[tuple[str, ...], ...]

CHAT = {
    "input": (("prompt_tokens",), ("input_tokens",)),
    "output": (("completion_tokens",), ("output_tokens",)),
    "read": (
        ("prompt_tokens_details", "cached_tokens"),
        ("prompt_cache_hit_tokens",),
        ("cache_read_input_tokens",),
        ("cached_tokens",),
    ),
    "write": (
        ("prompt_tokens_details", "cache_write_tokens"),
        ("prompt_tokens_details", "cache_creation_input_tokens"),
        ("cache_creation_input_tokens",),
        ("cache_write_tokens",),
    ),
}
ANTHROPIC = {
    "input": (("input_tokens",),),
    "output": (("output_tokens",),),
    "read": (("cache_read_input_tokens",),),
    "write": (("cache_creation_input_tokens",),),
}


@dataclass(frozen=True)
class Audit:
    status: Status
    raw: Any
    prompt: int | None = None
    uncached: int | None = None
    output: int | None = None
    read: int | None = None
    write: int | None = None
    error: str | None = None


def _counter(raw: dict[str, Any], paths: Paths) -> int | None:
    values: set[int] = set()
    for path in paths:
        cursor: Any = raw
        for key in path:
            if not isinstance(cursor, dict):
                raise TypeError(f"invalid parent for {'.'.join(path)}")
            if key not in cursor:
                break
            cursor = cursor[key]
        else:
            if type(cursor) is not int or cursor < 0:
                raise ValueError(f"invalid count at {'.'.join(path)}")
            values.add(cursor)
    if len(values) > 1:
        raise ValueError(f"conflicting aliases: {paths}")
    return next(iter(values), None)


def _prompt_buckets(
    inp: int | None, read: int | None, write: int | None, schema: str
) -> tuple[int | None, int | None, int]:
    known_cache = (read or 0) + (write or 0)
    if schema == "chat":
        prompt = inp
        minimum_prompt = prompt if prompt is not None else known_cache
        if prompt is not None and known_cache > prompt:
            raise ValueError("cache exceeds prompt")
        uncached = (
            prompt - known_cache
            if prompt is not None and read is not None and write is not None
            else None
        )
    else:
        uncached = inp
        minimum_prompt = (inp or 0) + known_cache
        prompt = (
            minimum_prompt
            if inp is not None and read is not None and write is not None
            else None
        )
    return prompt, uncached, minimum_prompt


def _validate_total(
    prompt: int | None, output: int | None, total: int | None, minimum_prompt: int
) -> None:
    if total is not None and minimum_prompt + (output or 0) > total:
        raise ValueError("known counts exceed total")
    if (
        prompt is not None
        and output is not None
        and total is not None
        and prompt + output != total
    ):
        raise ValueError("total inconsistent with prompt and output")


def _buckets(
    raw: dict[str, Any], schema: str
) -> tuple[int | None, int | None, int | None, int | None, int | None]:
    fields = CHAT if schema == "chat" else ANTHROPIC
    inp, output, read, write = (_counter(raw, paths) for paths in fields.values())
    total = _counter(raw, (("total_tokens",),))
    prompt, uncached, minimum_prompt = _prompt_buckets(inp, read, write, schema)
    _validate_total(prompt, output, total, minimum_prompt)
    return prompt, uncached, output, read, write


def audit_usage(raw: Any, schema: str) -> Audit:
    """Validate an explicit wire schema; never infer missing cache counters."""
    snapshot = deepcopy(raw)
    if not isinstance(snapshot, dict) or schema not in ("chat", "anthropic"):
        return Audit("invalid", snapshot, error="unsupported schema or usage object")
    try:
        values = _buckets(snapshot, schema)
    except (ValueError, TypeError) as exc:
        return Audit("invalid", snapshot, error=str(exc))
    return Audit("partial" if None in values else "valid", snapshot, *values)
