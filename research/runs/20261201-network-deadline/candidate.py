"""Experimental one-shot HTTP body cancellation; no production wiring."""
import http.client
import socket
import threading
import time

from stream_evidence import read_sse


def cancellation_handle(connected):
    """Duplicate the transport fd only for shutdown; works for TLS sockets too."""
    return socket.fromfd(connected.fileno(), connected.family, connected.type, connected.proto)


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

class CapturedBody:
    """Bounded line adapter over read1; retain observed partial body on failure.

    The capture is the decoded HTTP entity, not TCP/TLS or chunk framing.
    Successful reads stop at the decoder's terminal line, as before.
    """
    def __init__(self, source):
        self.source = source.response
        self.debug = source.debug
        self.on_read = source.on_read
        self.pending = bytearray()

    def consume(self, size):
        data = bytes(self.pending[:size])
        del self.pending[:size]
        self.debug.append(data)
        if data and self.on_read is not None:
            self.on_read()
        return data

    def readline(self, limit):
        while True:
            end = self.pending.find(b"\n", 0, limit)
            if end >= 0:
                return self.consume(end + 1)
            if len(self.pending) >= limit:
                return self.consume(limit)
            data = self.source.read1(min(8192, limit - len(self.pending)))
            if not data:
                return self.consume(len(self.pending))
            self.pending.extend(data)

    def preserve_pending(self):
        if self.pending:
            self.debug.append(bytes(self.pending))
            self.pending.clear()


def read_preserving_deadline(response, evidence, cancellation_socket, deadline, **options):
    source = CapturedBody(response)
    try:
        yield from read_hard_deadline(source, evidence, cancellation_socket, deadline, **options)
    except (OSError, ValueError, http.client.HTTPException):
        # Do not feed a truncated line to the SSE decoder just to capture it.
        source.preserve_pending()
        raise
