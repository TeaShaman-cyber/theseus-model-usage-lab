"""Opt-in, buffered transport recovery within one native logical turn.

The exclusive turn reservation remains the admission boundary. Each physical
attempt has independent custody; only the terminal selected attempt is linked
into the ordinary turn receipt. Never retry a policy, parser, custody or
downstream delivery failure. No provider fallback.
"""
from contextlib import ExitStack
import http.client
import os
import time

from native_comparison import BufferedClient
from network_deadline import body_guard, DeadlineReader
from response_journal import ResponseJournal
from stream_evidence import StreamEvidence
from wire_debug import WireDebug, encoded


class IncompleteProviderStream(ValueError):
    pass


def retry_wait(client, retry_number):
    end = time.monotonic() + 2 ** (retry_number - 1)
    while time.monotonic() < end:
        client.pulse()
        if client.error is not None:
            raise client.error
        time.sleep(min(.25, max(0, end - time.monotonic())))


def known_nonzero(row):
    return any(type(row[k]) not in (int, float) or row[k] != 0
               for k in ("cost", "estimated_cost") if k in row)


def capture_attempt(handler, path, initial, payload, wire, client):
    """One fresh provider connection; the only retryable errors are early
    provider EOF or IncompleteRead before validated content delivery."""
    row = dict(initial)
    row["downstream_delivery"] = "NOT_STARTED"
    stream = StreamEvidence(row)
    start = time.time_ns()
    error = None
    retryable = False
    with ExitStack() as resources:
        fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        resources.callback(os.close, fd)
        debug = WireDebug(fd, request_limit=handler.request_limit)
        handler.debug = debug
        journal = ResponseJournal(fd, row["logical_id"], advertised_tools=True,
                                  final_limit=handler.request_limit)
        try:
            handler.start_debug(debug, journal, row, payload, wire)
            response, window = handler.open_provider(resources, wire, journal, row)
            with body_guard(window) as check:
                handler.check_response(response, debug, row)
                source = debug.wrap(response, client.pulse)
                if check is not None:
                    source = DeadlineReader(source, check)
                try:
                    buffered, events = handler.deliver_stream(source, stream)
                except http.client.IncompleteRead:
                    retryable = True
                    raise
            if not stream.done:
                retryable = True
                raise IncompleteProviderStream("provider EOF before DONE")
            row["stream_done"] = True
            handler.validate_response_proposals(events)
            if known_nonzero(row):
                raise ValueError("nonzero subscription cost")
            if row.get("finish") == "stop":
                handler.save_final(journal, row, events, wire)
                if row.get("capture_status") != "SAVED":
                    raise ValueError("final custody failed")
            debug.sync()
            row["downstream_delivery"] = "ATTEMPTED"
            client.deliver(buffered)
            row["downstream_delivery"] = "WRITTEN"
        except (OSError, ValueError, TypeError, KeyError, http.client.HTTPException) as exc:
            error = exc
            row.update(transport_error=True, transport_error_class=type(exc).__name__)
            if row["downstream_delivery"] == "ATTEMPTED":
                row["downstream_delivery"] = "FAILED"
            retryable = (retryable and isinstance(exc, (http.client.IncompleteRead, IncompleteProviderStream))
                         and not stream.done and not known_nonzero(row)
                         and client.error is None and row["downstream_delivery"] == "NOT_STARTED")
        call = stream.finish(start, time.time_ns())
        # A capture failure is never retryable, even after an upstream EOF.
        handler.finish_debug(debug, row)
        if row["wire_capture_status"] != "SAVED":
            raise ValueError("attempt custody failed")
        call.update(wire_capture_status=row["wire_capture_status"])
        debug.write_record("attempt-summary.json", encoded(call))
    return row, call, error, retryable


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def publish_selected(root, attempt):
    """Keep the original immutable attempt files; publish compatible view."""
    for source in sorted(attempt.iterdir()):
        if source.is_file():
            os.link(source, root / source.name, follow_symlinks=False)
    sync_directory(root)


def handle_retry_review(handler, resources):
    from repository_relay import nano_subscription_usage, require_subscription
    row = None
    client = None
    selected = None
    attempts = []
    start = time.time_ns()
    try:
        payload, row = handler.admitted_payload()
        wire = handler.provider_payload(payload)
        _, root_debug = handler.prepare_capture(resources, row, wire)
        root = handler.server.custody / row["logical_id"]
        (root / "attempts").mkdir(mode=0o700)
        sync_directory(root)
        initial = dict(row)
        client = BufferedClient(handler, row)
        client.start()
        if client.error is not None:
            raise client.error
        for number in range(1, handler.server.transport_retries + 2):
            if number > 1:
                retry_wait(client, number - 1)
                require_subscription(nano_subscription_usage())
                if client.error is not None:
                    raise client.error
            path = root / "attempts" / f"{number:02d}"
            path.mkdir(mode=0o700)
            sync_directory(path.parent)
            attempt_row, call, error, retryable = capture_attempt(
                handler, path, initial, payload, wire, client)
            attempts.append(call)
            selected = (path, attempt_row, call)
            if error is None or not retryable or number > handler.server.transport_retries:
                break
        path, attempt_row, call = selected
        publish_selected(root, path)
        row.update(attempt_row)
        root_debug.write_record("attempt-selection.json", encoded({
            "schema": 1, "selected": path.name, "attempts": len(attempts),
            "delivered": row["downstream_delivery"] == "WRITTEN"}))
        if error is not None:
            handler.record_failure(row, True, error)
    except (OSError, ValueError, TypeError, KeyError, http.client.HTTPException) as exc:
        if row is not None and selected is not None:
            row.update(selected[1])
            # Retain the last complete attempt record if readmission fails.
            # Do not republish over any partially published selection.
            if not (root / "attempt-selection.json").exists() and not (root / "wire-terminal.json").exists():
                try:
                    publish_selected(root, selected[0])
                    root_debug.write_record("attempt-selection.json", encoded({
                        "schema": 1, "selected": selected[0].name,
                        "attempts": len(attempts), "delivered": False,
                        "stop_error": type(exc).__name__}))
                except OSError:
                    row["selection_capture_error"] = True
        handler.record_failure(row, client is not None, exc)
    finally:
        if row is not None:
            # Only the delivered logical response participates in tool correlation.
            delivered = row.get("downstream_delivery") == "WRITTEN"
            call = dict(selected[2]) if selected is not None else dict(row)
            call.update(row)
            call.update(start=start, end=time.time_ns(),
                        proposed=call.get("proposed", []) if delivered else [],
                        transport_attempts=len(attempts),
                        transport_retries=max(0, len(attempts)-1),
                        failed_attempts=[a for a in attempts if a.get("downstream_delivery") != "WRITTEN"])
            handler.server.budget.observer.calls.append(call)
