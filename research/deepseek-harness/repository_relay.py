"""Read-only native repository turns through the existing buffered relay."""
import hashlib
import http.client
import http.server
import json
import math
import os
from pathlib import Path, PurePosixPath
import stat

from dispatch_identity import envelope
from live import unique_fields, ToolPolicyError
from native_comparison import ComparisonHandler, collect_proposals
from network_deadline import NetworkDeadlines
from provider_experiment import MODEL as PROVIDER_MODEL
from response_journal import ResponseJournal
from smoke import MODEL
from stream_evidence import read_sse
from wire_debug import WireDebug, MAX_RESPONSE, encoded

# Byte safety bounds, not model token limits. A 1M-token context is not 1MB.
# 32 MiB also matches the existing response capture envelope.
REQUEST_BYTES = 32 * 1024 * 1024
TOOLS = {"read", "grep", "glob"}


def digest(data):
    return hashlib.sha256(data).hexdigest()


class RepositoryBudget:
    def __init__(self, observer, *, output_cap, max_requests=None, estimated_usd_limit=None):
        if type(output_cap) is not int or not 1 <= output_cap <= 393216:
            raise ValueError("outside documented provider output range")
        if max_requests is not None and (type(max_requests) is not int or max_requests < 1):
            raise ValueError("invalid authorized request budget")
        if estimated_usd_limit is not None and (
                type(estimated_usd_limit) not in (int,float)
                or not math.isfinite(estimated_usd_limit) or estimated_usd_limit <= 0):
            raise ValueError("invalid estimated spend limit")
        self.estimated_usd_limit = estimated_usd_limit
        self.stop_reason = None
        self.output_cap = output_cap
        self.max_requests = max_requests
        self.observer = observer
        self.allowed_paths = {}  # buffered delivery
        self.requests = []
        self.failed = False

    def admit(self, body):
        names = [t["function"]["name"] for t in body.get("tools", [])]
        if (self.failed or body.get("model") != MODEL or body.get("stream") is not True
                or type(body.get("max_tokens")) is not int
                or not 1 <= body["max_tokens"] <= self.output_cap
                or body.get("thinking") != {"type":"enabled"}
                or body.get("reasoning_effort") != "low"
                or set(names) != TOOLS or len(names) != len(TOOLS)
                or not isinstance(body.get("messages"), list)):
            raise ValueError("repository request outside configured profile")
        if self.max_requests is not None and len(self.requests) >= self.max_requests:
            raise ValueError("authorized request budget exhausted")
        self.check_estimated_spend()
        row = {"provider":"deepinfra","model":PROVIDER_MODEL,"tools":sorted(names),
               "max_tokens":body["max_tokens"],"http":None,"finish":None,"usage":None}
        self.requests.append(row)
        return row


    def check_estimated_spend(self):
        """Admission threshold on prior estimates, not a hard billing cap."""
        if self.estimated_usd_limit is None:
            return
        costs = []
        for row in self.requests:
            cost = row.get("estimated_cost",row.get("cost"))
            if (not row.get("stream_done") or type(cost) not in (int,float)
                    or not math.isfinite(cost) or cost < 0):
                self.stop_reason = "estimated_cost_unknown"
                raise ValueError("previous request cost unknown")
            costs.append(cost)
        if math.fsum(costs) >= self.estimated_usd_limit:
            self.stop_reason = "estimated_spend_threshold"
            raise ValueError("estimated spend threshold reached")


def allowed_path(raw, root):
    if not isinstance(raw, str) or not raw or "\x00" in raw or root is None:
        return False
    path = PurePosixPath(raw)
    if ".." in path.parts:
        return False
    try:
        # The supervisor owns an immutable, symlink-free public source snapshot.
        target = (root / path).resolve()
        return target.is_relative_to(root)
    except (OSError, RuntimeError, ValueError):
        return False


def validate_proposals(events, root):
    seen = set()
    for name, raw, cid in collect_proposals(events):
        if name not in TOOLS or not cid or cid in seen:
            raise ToolPolicyError("repository_tool_identity")
        seen.add(cid)
        args = json.loads(raw, object_pairs_hook=unique_fields)
        if not isinstance(args, dict):
            raise ToolPolicyError("repository_tool_arguments")
        path = args.get("file_path") if name == "read" else args.get("path", ".")
        if not allowed_path(path, root):
            raise ToolPolicyError("repository_tool_path")


class RepositoryHandler(ComparisonHandler):
    request_limit = REQUEST_BYTES

    def provider_connection(self):
        if self.server.mock_port is not None:
            return http.client.HTTPConnection("127.0.0.1", self.server.mock_port, timeout=45)
        return super().provider_connection()

    def provider_path(self):
        return "/v1/chat/completions" if self.server.mock_port is not None else super().provider_path()

    def prepare_capture(self, resources, row, wire):
        if len(wire) > self.request_limit:
            raise ValueError("provider request byte envelope exceeded")
        # Same message history is not a new turn. Directory creation is exclusive;
        # never delete reservations or restart a consumed run on failure.
        messages = json.loads(wire)["messages"]
        identity = digest(encoded(messages))
        root = self.server.custody
        turn = root / identity
        turn.mkdir(mode=0o700)
        parent = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(parent)
        finally:
            os.close(parent)
        fd = os.open(turn, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        resources.callback(os.close, fd)
        self.debug = WireDebug(fd, request_limit=self.request_limit)
        row.update(capture_status="NOT_SAVED",downstream_delivery="NOT_STARTED",
                   logical_id=identity,request_bytes=len(wire))
        return ResponseJournal(fd,identity,advertised_tools=True,final_limit=MAX_RESPONSE), self.debug

    def reserve_dispatch(self, journal, connection, path, wire, row):
        record = {"schema":1,"state":"RESERVED","logical_id":row["logical_id"],
                  **envelope(connection,path,wire,advertised_tools=True)}
        data = encoded(record)
        self.debug.write_record("dispatch-reservation.json",data)
        row.update(dispatch_status="RESERVED",dispatch_sha256=digest(data))

    def deliver_stream(self, response, stream):
        buffered, events = [], []
        for line,event in read_sse(response,stream,forbidden=self.server.provider_key.encode(),
                                   max_stream=MAX_RESPONSE,max_line=REQUEST_BYTES):
            buffered.append(line)
            if event is not None:
                events.append(event)
        return buffered,events

    def validate_response_proposals(self, events):
        validate_proposals(events,self.server.fixture_repo)


def validate_snapshot(root):
    """Only regular files/directories in the supervisor's immutable snapshot."""
    for directory, dirs, files in os.walk(root, followlinks=False):
        for name in dirs + files:
            path = Path(directory) / name
            mode = path.lstat().st_mode
            if name == ".git" or not (stat.S_ISDIR(mode) or stat.S_ISREG(mode)):
                raise ValueError("repository snapshot contains unsupported entry")



def repository_server(budget, custody, *, mock_port, repo=None, deadlines=None):
    custody = custody.resolve(strict=True)
    info = custody.stat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & 0o077:
        raise ValueError("private custody directory required")
    if mock_port is None and ((budget.max_requests is None and budget.estimated_usd_limit is None)
                              or deadlines is None or repo is None):
        raise ValueError("live review requires explicit budget, deadlines and source scope")
    if repo is not None:
        repo = repo.resolve(strict=True)
        validate_snapshot(repo)
    server = http.server.HTTPServer(("127.0.0.1",0),RepositoryHandler)
    server.budget = budget
    server.custody = custody
    server.fixture_repo = repo
    server.mock_port = mock_port
    server.provider_key = "loopback-only"
    server.network_deadlines = deadlines or NetworkDeadlines(120,600,610)
    return server
