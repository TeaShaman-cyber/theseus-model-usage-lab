"""Experimental one-shot HTTP body cancellation; no production wiring."""
import http.client
import socket
import threading
import time

from stream_evidence import read_sse


def read_hard_deadline(response, evidence, cancellation_socket, deadline, **options):
    """Cancel the underlying socket, not just the next decoded line.

    Caller owns a duplicate of the connected socket acquired before getresponse.
    The connection is single-use. The deadline covers body decoding, not headers,
    local filesystem flushes, downstream writes or process scheduling guarantees.
    """
    finished = threading.Event()
    expired = threading.Event()

    def cancel():
        if not finished.wait(max(0, deadline - time.monotonic())):
            expired.set()
            try:
                cancellation_socket.shutdown(socket.SHUT_RDWR)
            except OSError:
                # The peer may already have closed. The reader still checks time.
                pass

    def check_deadline():
        if expired.is_set() or time.monotonic() >= deadline:
            raise TimeoutError("hard body deadline")

    worker = threading.Thread(target=cancel, name="body-deadline")
    worker.start()
    try:
        check_deadline()
        for item in read_sse(response, evidence, deadline=deadline, **options):
            check_deadline()
            yield item
        check_deadline()  # EOF must not bypass the deadline.
    except (OSError, ValueError, http.client.HTTPException) as exc:
        if expired.is_set() or time.monotonic() >= deadline:
            raise TimeoutError("hard body deadline") from exc
        raise
    finally:
        finished.set()
        worker.join()
