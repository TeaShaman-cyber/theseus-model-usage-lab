"""Opt-in single-packet admission in the response journal's private directory."""
import hashlib
import http.client
import json
import os
import re
import stat

from live import unique_fields
from response_journal import FINAL_NAME, TEMP_NAME

MARKER = "dispatch-reservation.json"


def envelope(connection, path, wire, *, advertised_tools=False):
    body = json.loads(wire, object_pairs_hook=unique_fields)
    if not isinstance(body, dict):
        raise ValueError("invalid request object")
    model = body.get("model")
    if not isinstance(model, str) or not model or (not advertised_tools and body.get("tools")):
        raise ValueError("invalid no-tool request model")
    if not isinstance(body.get("messages"), list):
        raise ValueError("invalid messages")
    if not isinstance(connection, http.client.HTTPConnection) or connection._tunnel_host:
        raise ValueError("direct HTTP connection required")
    if not path.startswith("/") or path.startswith("//"):
        raise ValueError("origin-form path required")
    scheme = "https" if isinstance(connection, http.client.HTTPSConnection) else "http"
    return {"method":"POST", "endpoint":[scheme, connection.host, connection.port, path],
            "model":model, "wire_sha256":hashlib.sha256(wire).hexdigest()}


class PacketDispatch:
    def __init__(self, directory_fd, logical_id):
        info = os.fstat(directory_fd)
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & 0o077:
            raise ValueError("private owned directory required")
        if not isinstance(logical_id, str) or not re.fullmatch(r"[a-f0-9]{64}", logical_id):
            raise ValueError("invalid supervisor identity")
        self.directory_fd = directory_fd
        self.logical_id = logical_id

    def reserve(self, journal, connection, path, wire, row):
        if journal is None or not os.path.samestat(os.fstat(journal.directory_fd), os.fstat(self.directory_fd)):
            raise ValueError("dispatch requires matching response journal directory")
        record = {"schema":1,"state":"RESERVED","logical_id":self.logical_id,
                  **envelope(connection,path,wire)}
        data = (json.dumps(record,sort_keys=True)+"\n").encode()
        row["dispatch_status"] = "BLOCKED"
        self.reject_prior_custody()
        self.persist(data)
        row.update(dispatch_status="RESERVED", logical_id=self.logical_id,
                   dispatch_sha256=hashlib.sha256(data).hexdigest())

    def reject_prior_custody(self):
        for name in (FINAL_NAME, TEMP_NAME):
            try:
                os.stat(name, dir_fd=self.directory_fd, follow_symlinks=False)
            except FileNotFoundError:
                continue
            raise ValueError("prior response custody exists")

    def persist(self, data):
        fd = os.open(MARKER, os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_WRONLY,
                     0o600, dir_fd=self.directory_fd)
        # Any failure leaves the marker in place and prevents dispatch.
        with os.fdopen(fd,"wb") as stream:
            if stream.write(data) != len(data):
                raise OSError("short reservation write")
            stream.flush()
            os.fsync(stream.fileno())
        os.fsync(self.directory_fd)
