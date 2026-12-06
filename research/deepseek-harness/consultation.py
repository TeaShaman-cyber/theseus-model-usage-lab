"""Bounded paid consultation: durable response custody, then offline delivery."""

import argparse
import hashlib
import http.client
import json
import os
import re
import stat
import sys
import time
import urllib.request
from contextlib import contextmanager
from pathlib import Path

from repository_relay import NANO_HOST, nano_subscription_usage, require_subscription
from response_journal import ResponseJournal, choice_text
from stream_evidence import StreamEvidence, read_sse
from wire_debug import MAX_RESPONSE, WireDebug, encoded

MODELS = {"google/gemini-4-neon", "google/gemini-4-argon"}
SUBSCRIPTION_MODELS = {
    "deepseek/deepseek-v4.1-flash-1017:thinking",
    "z-ai/glm-5.4:thinking",
    "moonshotai/kimi-k2.7-code",
    "xiaomi/mimo-v2.6-pro",
}
PROFILES = {"openrouter": MODELS, "nanogpt": SUBSCRIPTION_MODELS}
ROOT = Path.home() / ".local/share/theseus-consultations"
HOST = "openrouter.int.exe.xyz"
ENDPOINT = "/api/v1/chat/completions"
MAX_TOKENS = 8192
MAX_PROMPT = 24000
ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,95}")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def _connection(provider):
    return http.client.HTTPSConnection(
        {"openrouter": HOST, "nanogpt": NANO_HOST}[provider], timeout=90
    )


def _admit_subscription(model):
    require_subscription(nano_subscription_usage())
    with urllib.request.urlopen(
        f"https://{NANO_HOST}/api/subscription/v1/models", timeout=15
    ) as response:
        catalog = json.load(response)
    if model not in {entry["id"] for entry in catalog["data"]}:
        raise ValueError("model not in current subscription catalog")


def _private(fd):
    info = os.fstat(fd)
    if (
        not stat.S_ISDIR(info.st_mode)
        or info.st_uid != os.geteuid()
        or info.st_mode & 0o077
    ):
        raise ValueError("private owned consultation directory required")


@contextmanager
def directory(root, name, *, create=False):
    if not isinstance(name, str) or not ID.fullmatch(name):
        raise ValueError("invalid consultation ID")
    if create:
        Path(root).mkdir(mode=0o700, parents=True, exist_ok=True)
    root_fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        _private(root_fd)
        if create:
            os.mkdir(name, mode=0o700, dir_fd=root_fd)
            os.fsync(root_fd)
        try:
            fd = os.open(
                name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=root_fd
            )
        except NotADirectoryError as exc:
            raise ValueError("invalid consultation directory") from exc
        try:
            _private(fd)
            yield fd
        finally:
            os.close(fd)
    finally:
        os.close(root_fd)


def _read(fd, name, limit):
    with os.fdopen(
        os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd), "rb"
    ) as file:
        info = os.fstat(file.fileno())
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.geteuid()
            or info.st_mode & 0o077
        ):
            raise ValueError("invalid custody file")
        data = file.read(limit + 1)
    if len(data) > limit:
        raise ValueError("custody size limit")
    return data


def _json(fd, name):
    return json.loads(_read(fd, name, 2 * 1024 * 1024))


def _collect(connection, debug, stream, row, wire):
    events = []
    connection.request(
        "POST",
        ENDPOINT,
        wire,
        {"Content-Type": "application/json", "Accept": "text/event-stream"},
    )
    response = connection.getresponse()
    row["http"] = response.status
    debug.response_headers(response)
    if response.status != 200 or "text/event-stream" not in response.getheader(
        "Content-Type", ""
    ):
        debug.error_body(response)
        raise ValueError("provider response rejected")
    for _, event in read_sse(
        debug.wrap(response),
        stream,
        deadline=time.monotonic() + 180,
        max_stream=MAX_RESPONSE,
    ):
        if event is not None:
            events.append(event)
            for key in ("id", "model", "provider"):
                if isinstance(event.get(key), str):
                    row["provider_" + key] = event[key]
            for choice in event.get("choices", []):
                choice_text(choice)
    return events


def run(root, name, model, prompt, *, authorized=False, provider="openrouter"):
    if not authorized:
        raise PermissionError("explicit consultation authorization required")
    if (
        model not in PROFILES.get(provider, ())
        or not isinstance(prompt, str)
        or not prompt.strip()
        or len(prompt.encode()) > MAX_PROMPT
    ):
        raise ValueError("unsupported model or prompt")
    if provider == "nanogpt":
        _admit_subscription(model)
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": True,
        "stream_options": {"include_usage": True},
        "max_tokens": MAX_TOKENS,
    }
    if provider == "nanogpt":
        payload["reasoning_effort"] = (
            "high" if model == "z-ai/glm-5.4:thinking" else "medium"
        )
    else:
        payload.update(
            reasoning={"effort": "medium"},
            provider={"allow_fallbacks": False, "require_parameters": True},
        )
    wire = encoded(payload)
    with directory(root, name, create=True) as fd:
        debug = WireDebug(fd)
        journal = ResponseJournal(fd, digest(prompt.encode()))
        row = {
            "status": "INCOMPLETE",
            "model": model,
            "provider": provider,
            "tools": [],
            "request_sha256": digest(wire),
        }
        debug.write_record("dispatch-reservation.json", encoded(row))
        debug.start(wire, wire)
        stream = StreamEvidence(row)
        start = time.time_ns()
        connection = _connection(provider)
        try:
            events = _collect(connection, debug, stream, row, wire)
            stream.finish(start, time.time_ns())
            debug.sync()
            if row["outcome"] == "stop" and not stream.proposed and not debug.truncated:
                journal.save(row, events, wire)
                row["status"] = "COMPLETED"
        except (
            OSError,
            ValueError,
            TypeError,
            KeyError,
            http.client.HTTPException,
        ) as exc:
            row.update(transport_error=True, transport_error_class=type(exc).__name__)
        finally:
            connection.close()
            stream.finish(start, time.time_ns())
            row["seconds"] = round((time.time_ns() - start) / 1e9, 3)
            debug.finish(row)
            debug.write_record("consultation-receipt.json", encoded(row))
        return row


def _optional_json(fd, name):
    try:
        return _json(fd, name)
    except FileNotFoundError:
        return None


def recover(root, name):
    """Recover committed text even if the later diagnostic receipt was lost."""
    with directory(root, name) as fd:
        row = _optional_json(fd, "consultation-receipt.json")
        terminal = _optional_json(fd, "wire-terminal.json")
        record = _optional_json(fd, "provider-final.json")
        if record is None:
            if row is None:
                return {"status": "BILLING_UNCERTAIN"}
            if row.get("status") == "COMPLETED":
                raise ValueError("missing final response")
            return row
        raw = _read(fd, "provider-response.sse", MAX_RESPONSE)
        wire = _read(fd, "provider-request.json", 65536)
        reservation = _json(fd, "dispatch-reservation.json")
        answer = record["final_content"]
        if (
            record.get("provider_complete") is not True
            or record.get("wire_sha256") != digest(wire)
            or reservation.get("request_sha256") != digest(wire)
            or record.get("final_sha256") != digest(answer.encode())
        ):
            raise ValueError("final response integrity mismatch")
        if terminal is not None and (
            digest(raw) != terminal["response_sha256"]
            or terminal.get("truncated")
            or terminal.get("http") != 200
            or terminal.get("stream_done") is not True
            or terminal.get("finish") != "stop"
        ):
            raise ValueError("response integrity mismatch")
        if row is not None and (
            row.get("status") != "COMPLETED"
            or row.get("request_sha256") != digest(wire)
        ):
            raise ValueError("receipt disagreement")
        import io

        from response_journal import final_content

        evidence = StreamEvidence({})
        events = [
            event
            for _, event in read_sse(io.BytesIO(raw), evidence, max_stream=MAX_RESPONSE)
            if event is not None
        ]
        if (
            not evidence.done
            or evidence.row.get("finish") != "stop"
            or final_content(events) != answer
        ):
            raise ValueError("journal/wire disagreement")
        if row is None:
            row = {
                "status": "COMPLETED",
                "model": record.get("model"),
                "usage": record.get("usage"),
                "receipt_missing": True,
            }
        return {**row, "answer": answer}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    start = sub.add_parser("run")
    start.add_argument("id")
    start.add_argument("model", choices=sorted(MODELS | SUBSCRIPTION_MODELS))
    start.add_argument("--provider", choices=sorted(PROFILES), default="openrouter")
    authorization = start.add_mutually_exclusive_group()
    authorization.add_argument("--authorize-paid", action="store_true")
    authorization.add_argument("--authorize-subscription", action="store_true")
    get = sub.add_parser("get")
    get.add_argument("id")
    args = parser.parse_args()
    if args.action == "run":
        result = run(
            ROOT,
            args.id,
            args.model,
            sys.stdin.read(MAX_PROMPT + 1),
            provider=args.provider,
            authorized=(
                args.authorize_paid
                if args.provider == "openrouter"
                else args.authorize_subscription
            ),
        )
    else:
        result = recover(ROOT, args.id)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
