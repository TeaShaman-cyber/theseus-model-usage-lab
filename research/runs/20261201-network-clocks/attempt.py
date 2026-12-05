"""Experimental post-dispatch header and body deadline composition."""
from dataclasses import dataclass
import http.client
import socket
import threading
import time

from candidate import read_preserving_deadline


@dataclass(frozen=True)
class Bound:
    end: float
    kind: str

    @classmethod
    def choose(cls, total, phase_end, phase):
        # The total bound takes precedence on an exact tie.
        if total <= phase_end:
            return cls(total, "TOTAL_TIMEOUT")
        return cls(phase_end, phase + "_TIMEOUT")

    def elapsed(self):
        return time.monotonic() >= self.end

    def reason(self, phase):
        return self.kind if self.elapsed() else phase + "_IDLE"


def get_headers(connection, handle, bound):
    """Interrupt header reads; the caller owns the one-shot connection and fd."""
    expired = threading.Event()

    def cancel():
        expired.set()
        try:
            handle.shutdown(socket.SHUT_RDWR)
        except OSError:
            # Socket may already have closed; deadline remains authoritative.
            pass

    if bound.elapsed():
        raise TimeoutError(bound.kind)
    timer = threading.Timer(max(0, bound.end - time.monotonic()), cancel)
    timer.start()
    try:
        try:
            response = connection.getresponse()
        except (OSError, http.client.HTTPException) as exc:
            if expired.is_set() or bound.elapsed():
                raise TimeoutError(bound.kind) from exc
            if isinstance(exc, TimeoutError):
                raise TimeoutError("HEADER_IDLE") from exc
            raise
    finally:
        timer.cancel()
        timer.join()
    if expired.is_set() or bound.elapsed():
        response.close()
        raise TimeoutError(bound.kind)
    return response


def read_body(response, evidence, handle, bound):
    try:
        yield from read_preserving_deadline(response, evidence, handle, bound.end)
    except TimeoutError as exc:
        raise TimeoutError(bound.reason("BODY")) from exc
