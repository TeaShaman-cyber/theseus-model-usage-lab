"""Research-only single-owner admission, no external inference or durable retry."""
from contextlib import closing
from dataclasses import dataclass
import http.client
import math
import time

MAX_STARTS = 2


@dataclass(frozen=True)
class Request:
    path: str
    body: bytes


@dataclass(frozen=True)
class Result:
    outcome: str
    starts: int
    dispatches: int
    status: int | None = None


def decision(phase, starts, remaining):
    return phase in ("READY", "NOT_SENT") and 0 <= starts < MAX_STARTS and remaining > 0


def dispatch(connection, request, starts):
    # Crossing this boundary consumes the one dispatch even if request() raises.
    # No automatic reconnect inside HTTPConnection after explicit connect.
    connection.auto_open = 0
    try:
        connection.request("POST", request.path, body=request.body)
        with closing(connection.getresponse()) as response:
            return Result("RESPONSE_OBSERVED", starts, 1, response.status)
    except (OSError, http.client.HTTPException):
        return Result("AMBIGUOUS", starts, 1)


def execute(request, factory, *, deadline_seconds, clock=time.monotonic):
    if not math.isfinite(deadline_seconds) or deadline_seconds < 0:
        raise ValueError("invalid deadline")
    if type(request.body) is not bytes or type(request.path) is not str:
        raise ValueError("immutable request required")
    deadline = clock() + deadline_seconds
    starts = 0
    phase = "READY"
    while True:
        remaining = deadline - clock()
        if not decision(phase, starts, remaining):
            outcome = "EXPIRED" if remaining <= 0 else "EXHAUSTED"
            return Result(outcome, starts, 0)
        starts += 1
        with closing(factory(remaining)) as connection:
            result = attempt(connection, request, starts, deadline, clock)
        if result is not None:
            return result
        phase = "NOT_SENT"


def attempt(connection, request, starts, deadline, clock):
    if clock() >= deadline:
        return Result("EXPIRED", starts, 0)
    phase = connect_phase(connection)
    if phase == "NOT_SENT":
        return None
    if phase != "CONNECTED":
        return Result("CONNECT_FAILED", starts, 0)
    remaining = deadline - clock()
    if remaining <= 0:
        return Result("EXPIRED", starts, 0)
    connection.sock.settimeout(min(connection.timeout, remaining))
    return dispatch(connection, request, starts)


def connect_phase(connection):
    try:
        connection.connect()
    except ConnectionRefusedError:
        # The sole admitted failure: explicit connect before any POST.
        return "NOT_SENT"
    except OSError:
        return "CONNECT_FAILED"
    return "CONNECTED"
