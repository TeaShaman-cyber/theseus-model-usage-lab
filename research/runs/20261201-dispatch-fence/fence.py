"""Research-only conservative dispatch fence on a private durable directory."""
import hashlib
import json
import os
import re
import stat


class AlreadyReserved(RuntimeError):
    """The logical turn is consumed or ambiguous, never automatically rearmed."""


def validate(directory_fd, identity, wire_sha256):
    info = os.fstat(directory_fd)
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid()
            or info.st_mode & 0o077):
        raise ValueError("private owned directory required")
    for value in (identity, wire_sha256):
        if not isinstance(value, str) or not re.fullmatch(r"[a-f0-9]{64}", value):
            raise ValueError("invalid identity or digest")


def marker_name(identity):
    return hashlib.sha256(identity.encode("ascii")).hexdigest()


def reserve(directory_fd, identity, wire_sha256):
    validate(directory_fd, identity, wire_sha256)
    data = (json.dumps({"schema":1,"id":identity,"wire_sha256":wire_sha256,
                        "state":"RESERVED"}, sort_keys=True)+"\n").encode()
    try:
        fd = os.open(marker_name(identity), os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW,
                     0o600, dir_fd=directory_fd)
    except FileExistsError as exc:
        raise AlreadyReserved(identity) from exc
    # Never unlink the marker on failure. Even empty records block admission.
    with os.fdopen(fd, "wb") as stream:
        if stream.write(data) != len(data):
            raise OSError("short reservation write")
        stream.flush()
        os.fsync(stream.fileno())
    os.fsync(directory_fd)


def dispatch_once(directory_fd, identity, wire_sha256, send):
    reserve(directory_fd, identity, wire_sha256)
    return send()
