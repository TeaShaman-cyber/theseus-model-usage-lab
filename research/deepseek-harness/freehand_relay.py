"""Isolated Freehand Chat Completions arm; reuse custody, not DSH tool policy.

Bash execution is isolated by the caller's OS boundary, not by inspecting
commands. The relay owns provider admission and the independent journal only.
"""
import http.server
import json
import socketserver

from live import unique_fields, ToolPolicyError
from native_comparison import collect_proposals
from network_deadline import NetworkDeadlines
from repository_relay import (RepositoryBudget, RepositoryHandler, GLM_MODEL,
                              _validate_custody_directory)

KEYS = {"model","stream","stream_options","max_tokens","reasoning_effort","messages","tools"}


class FreehandBudget(RepositoryBudget):
    def __init__(self, observer, *, output_cap, max_requests, mock=False):
        super().__init__(observer, output_cap=output_cap, max_requests=max_requests,
                         provider="nanogpt", model=GLM_MODEL)
        if max_requests is None or observer is None:
            raise ValueError("explicit external admission and observation required")
        self.mock = mock

    def admit(self, body):
        tools = body.get("tools")
        if (self.failed or set(body) != KEYS or body["model"] != GLM_MODEL
                or body["stream"] is not True or body["stream_options"] != {"include_usage":True}
                or type(body["max_tokens"]) is not int
                or not 1 <= body["max_tokens"] <= self.output_cap
                or body["reasoning_effort"] != "high"
                or not isinstance(body["messages"],list)
                or not isinstance(tools,list) or len(tools)!=1
                or tools[0].get("type")!="function"
                or tools[0].get("function",{}).get("name")!="bash"):
            raise ValueError("Freehand request outside fixed provider profile")
        if len(self.requests)>=self.max_requests:
            self.stop_reason="request_budget_exhausted"
            raise ValueError("authorized request budget exhausted")
        if not self.mock:
            self.check_estimated_spend()
        row={"request_index":len(self.requests)+1,"provider":"nanogpt",
             "model":GLM_MODEL,"tools":["bash"],"max_tokens":body["max_tokens"],
             "http":None,"finish":None,"usage":None}
        self.requests.append(row)
        return row


class FreehandHandler(RepositoryHandler):
    def setup(self):
        self.request.settimeout(15)
        super().setup()

    def provider_payload(self, payload):
        # The qualified client builds the exact provider profile. No hidden
        # context transformation, extra instructions or tool rewriting here.
        return payload

    def validate_response_proposals(self, events):
        calls=list(collect_proposals(events))
        ids=set()
        for name,raw,cid in calls:
            if name!="bash" or not cid or cid in ids:
                raise ToolPolicyError("freehand_tool_identity")
            ids.add(cid)
            args=json.loads(raw,object_pairs_hook=unique_fields)
            if not isinstance(args,dict) or not isinstance(args.get("command"),str):
                raise ToolPolicyError("freehand_tool_arguments")


def freehand_server(budget,custody,*,mock_port,deadlines,socket_path=None):
    if not isinstance(budget,FreehandBudget) or budget.mock != (mock_port is not None):
        raise ValueError("mock/live profile mismatch")
    if not isinstance(deadlines,NetworkDeadlines):
        raise ValueError("explicit deadlines required")
    custody=_validate_custody_directory(custody)
    if socket_path is None:
        if not budget.mock:
            raise ValueError("live profile requires private Unix bridge")
        server=http.server.HTTPServer(("127.0.0.1",0),FreehandHandler)
    else:
        server=socketserver.UnixStreamServer(str(socket_path),FreehandHandler)
    server.budget=budget
    server.custody=custody
    server.mock_port=mock_port
    server.provider_key="loopback-only"
    server.network_deadlines=deadlines
    server.scope_feedback=None
    server.transport_retries=0
    return server
