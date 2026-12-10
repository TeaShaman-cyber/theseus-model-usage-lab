"""Read-only native repository turns through the existing buffered relay."""
import hashlib
import http.client
import http.server
import json
import math
import os
from pathlib import Path, PurePosixPath
import stat
import urllib.request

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
NANO_HOST = "nanogpt.int.exe.xyz"
NANO_PATH = "/api/v1/chat/completions"
NANO_MODEL = "deepseek/deepseek-v4.1-flash-1017:thinking"
KIMI_MODEL = "moonshotai/kimi-k2.7-code"
MIMO_MODEL = "xiaomi/mimo-v2.6-pro"
GLM_MODEL = "z-ai/glm-5.4:thinking"


def nano_subscription_usage():
    with urllib.request.urlopen(
            f"https://{NANO_HOST}/api/subscription/v1/usage", timeout=15) as response:
        return json.load(response)


def require_subscription(usage):
    routing = usage.get("routing", {})
    if not (usage.get("active") is True
            and usage.get("allowOverage") is False
            and routing.get("billingMode") == "subscription_only"
            and routing.get("subscriptionRequestsPermitted") is True
            and routing.get("subscriptionQuotaAvailable") is True
            and routing.get("paidSpendPolicyAllowsBalance") is False
            and routing.get("paidOverageEnabled") is False):
        raise ValueError("NanoGPT subscription-only admission denied")



def nanogpt_messages(messages):
    """Preserve native reasoning history under DeepSeek's accepted wire field."""
    result = []
    for message in messages:
        if message.get("role") == "assistant" and "reasoning" in message:
            message = dict(message)
            reasoning = message.pop("reasoning")
            if ("reasoning_content" in message
                    and message["reasoning_content"] != reasoning):
                raise ValueError("conflicting assistant reasoning aliases")
            message["reasoning_content"] = reasoning
        result.append(message)
    return result


def digest(data):
    return hashlib.sha256(data).hexdigest()


class RepositoryBudget:
    def __init__(self, observer, *, output_cap, max_requests=None, estimated_usd_limit=None,
                 provider="deepinfra", model=None):
        if type(output_cap) is not int or not 1 <= output_cap <= 393216:
            raise ValueError("outside documented provider output range")
        if max_requests is not None and (type(max_requests) is not int or max_requests < 1):
            raise ValueError("invalid authorized request budget")
        if estimated_usd_limit is not None and (
                type(estimated_usd_limit) not in (int,float)
                or not math.isfinite(estimated_usd_limit) or estimated_usd_limit <= 0):
            raise ValueError("invalid estimated spend limit")
        if provider not in {"deepinfra", "nanogpt"}:
            raise ValueError("unsupported repository provider")
        if model is not None and (provider != "nanogpt" or model not in (KIMI_MODEL, MIMO_MODEL, GLM_MODEL)
                                  or output_cap > 65536):
            raise ValueError("unsupported explicit subscription model profile")
        self.model = model
        self.provider = provider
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
        native_model = self.model or MODEL
        thinking_ok = (("thinking" not in body and body.get("reasoning_effort") == "high")
                       if self.model in (KIMI_MODEL, MIMO_MODEL, GLM_MODEL) else
                       (body.get("thinking") == {"type":"enabled"} and body.get("reasoning_effort") == "low"))
        if (self.failed or body.get("model") != native_model or body.get("stream") is not True
                or type(body.get("n", 1)) is not int or body.get("n", 1) != 1
                or type(body.get("max_tokens")) is not int
                or not 1 <= body["max_tokens"] <= self.output_cap
                or not thinking_ok
                or set(names) != TOOLS or len(names) != len(TOOLS)
                or not isinstance(body.get("messages"), list)):
            raise ValueError("repository request outside configured profile")
        if self.max_requests is not None and len(self.requests) >= self.max_requests:
            self.stop_reason = "request_budget_exhausted"
            raise ValueError("authorized request budget exhausted")
        self.check_estimated_spend()
        row = {"request_index":len(self.requests) + 1,
               "provider":self.provider,
               "model":(self.model or NANO_MODEL) if self.provider == "nanogpt" else PROVIDER_MODEL,
               "tools":sorted(names),
               "max_tokens":body["max_tokens"],"http":None,"finish":None,"usage":None}
        self.requests.append(row)
        return row


    def check_estimated_spend(self):
        """Admission threshold on prior estimates, not a hard billing cap."""
        if self.provider == "nanogpt":
            for row in self.requests:
                costs = [row[key] for key in ("estimated_cost", "cost") if key in row]
                if (not row.get("stream_done")
                        or any(type(cost) not in (int, float) or cost != 0 for cost in costs)):
                    self.stop_reason = "subscription_incomplete_or_nonzero_cost"
                    raise ValueError("prior subscription request incomplete or nonzero cost")
            require_subscription(nano_subscription_usage())
            return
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

    def handle_review(self, resources):
        if getattr(self.server, "transport_retries", 0):
            from repository_transport_retry import handle_retry_review
            return handle_retry_review(self, resources)
        return super().handle_review(resources)

    def provider_connection(self):
        if self.server.mock_port is not None:
            return http.client.HTTPConnection("127.0.0.1", self.server.mock_port, timeout=45)
        if self.server.budget.provider == "nanogpt":
            return http.client.HTTPSConnection(NANO_HOST, timeout=1920)
        return super().provider_connection()

    def provider_path(self):
        if self.server.mock_port is not None:
            return "/v1/chat/completions"
        if self.server.budget.provider == "nanogpt":
            return NANO_PATH
        return super().provider_path()

    def provider_payload(self, payload):
        wire = super().provider_payload(payload)
        feedback = getattr(self.server, "scope_feedback", None)
        if feedback is not None or self.server.budget.provider == "nanogpt":
            body = json.loads(wire)
            if feedback is not None:
                body["messages"] = feedback.restore(body["messages"])
            if self.server.budget.provider == "nanogpt":
                body["model"] = getattr(self.server.budget, "model", None) or NANO_MODEL
                body["messages"] = nanogpt_messages(body["messages"])
                if body["model"] == MIMO_MODEL:
                    body["parallel_tool_calls"] = False
            wire = json.dumps(body).encode()
        return wire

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
        observer = self.server.budget.observer
        projection = getattr(observer, "context_projection", None)
        if callable(projection):
            try:
                projection(row, messages, len(wire))
            except Exception as exc:
                row["context_projection_error_class"] = type(exc).__name__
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
        feedback = getattr(self.server, "scope_feedback", None)
        if feedback is not None and stream.done:
            original = buffered
            buffered, events, records = feedback.project(buffered, events)
            if records:
                data = b"".join(buffered)
                if len(data) > MAX_RESPONSE or any(len(line)>REQUEST_BYTES for line in buffered):
                    raise ToolPolicyError("scope_projection_size")
                self.debug.write_record("native-delivery.sse", data)
                self.debug.write_record("scope-projection.json", encoded({
                    "schema":1,"original_sha256":digest(b"".join(original)),
                    "delivered_sha256":digest(data),"denials":records}))
                stream.row["scope_denials"] = len(records)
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



def _validate_retry_profile(budget, transport_retries):
    if (type(transport_retries) is not int or not 0 <= transport_retries <= 3
            or (transport_retries and budget.provider != "nanogpt")):
        raise ValueError("retry profile requires explicit subscription and 0..3 retries")


def _validate_custody_directory(custody):
    custody = Path(custody).resolve(strict=True)
    info = custody.stat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & 0o077:
        raise ValueError("private custody directory required")
    return custody


def _validate_repository_scope(repo):
    if repo is None:
        return None
    repo = Path(repo).resolve(strict=True)
    validate_snapshot(repo)
    return repo


def _validate_live_profile(budget, mock_port, deadlines, repo):
    if mock_port is None and (
            (budget.provider != "nanogpt" and budget.max_requests is None
             and budget.estimated_usd_limit is None)
            or deadlines is None or repo is None):
        raise ValueError("live review requires explicit budget, deadlines and source scope")


def _build_scope_feedback(enabled, repo, mock_port, budget):
    if not enabled:
        return None
    if repo is None or (mock_port is None and budget.provider != "nanogpt"):
        raise ValueError("scope feedback requires a local fixture or explicit subscription research profile")
    from repository_scope_feedback import ScopeFeedback
    return ScopeFeedback(repo)


def repository_server(budget, custody, *, mock_port, repo=None, deadlines=None,
                      scope_feedback=False, transport_retries=0):
    _validate_retry_profile(budget, transport_retries)
    custody = _validate_custody_directory(custody)
    _validate_live_profile(budget, mock_port, deadlines, repo)
    repo = _validate_repository_scope(repo)
    feedback = _build_scope_feedback(scope_feedback, repo, mock_port, budget)

    server = http.server.HTTPServer(("127.0.0.1", 0), RepositoryHandler)
    server.budget = budget
    server.custody = custody
    server.fixture_repo = repo
    server.mock_port = mock_port
    server.provider_key = "loopback-only"
    server.network_deadlines = deadlines or NetworkDeadlines(120, 600, 610)
    server.scope_feedback = feedback
    server.transport_retries = transport_retries
    return server
