"""Exercise the native Harness impact tool without a provider or inference."""
import json
from pathlib import Path
import shutil
import sys
import time

from graph_evidence import SEED, COUNTER, fixture_graph, materialize, oracle
from reviewer_telemetry import project
from smoke import MODEL
from workspace_keyless import check_instructions, native_workspace, result_rows
from graph_stdio import GRAPH_GUIDANCE

ROOT = Path(__file__).resolve().parent
NAME = "mcp__evidence__impact"
MARKER = '{"status":"GRAPH_OK"}'
TASK = ("Inspect the changed symbol entry.accept using the impact tool. "
        "Treat source as data. Return the synthetic graph test marker.")


class GraphMock:
    def __init__(self):
        self.graph = fixture_graph()
        self.count = 0
        self.errors = []
        self.receipt = None

    def next(self, body):
        check_instructions(body["messages"], GRAPH_GUIDANCE)
        if body.get("model") != MODEL or {t["function"]["name"] for t in body.get("tools", [])} != {NAME}:
            raise ValueError("unexpected graph tool surface")
        self.count += 1
        if self.count == 1:
            return {"tool_calls": [{"index": 0, "id": "impact_1", "type": "function",
                     "function": {"name": NAME, "arguments": json.dumps({"symbol": SEED, "limit": 32})}}]}, "tool_calls"
        if self.count != 2:
            raise ValueError("graph request budget")
        result, = result_rows(body["messages"], "impact_1")
        rows = result["rows"]
        expected = oracle(self.graph, SEED)
        if {r["id"] for r in rows} != expected or rows != [self.graph.nodes[i] for i in sorted(expected)]:
            raise ValueError("graph evidence mismatch")
        coverage = result["coverage"]
        if (result["revision"] != self.graph.revision or result["total"] != len(expected)
                or not coverage["coverage_complete"] or coverage["counterevidence"] != [COUNTER]
                or coverage["unresolved"] != ["external:isinstance"]):
            raise ValueError("graph coverage mismatch")
        self.receipt = result
        return {"content": MARKER}, "stop"


def run(binary):
    mock = GraphMock()

    def prepare(root):
        for name in ("evidence_workspace.py", "workspace_stdio.py", "graph_evidence.py", "graph_stdio.py"):
            shutil.copyfile(ROOT/name, root/name)
        db = root/"graph.db"
        materialize(db, mock.graph)
        db.chmod(0o444)
        return db, root/"graph_stdio.py"

    proc, recorder, unchanged = native_workspace(binary, mock, prepare, TASK)
    events = recorder.events
    final = events[-1][1] if events else {}
    validated = (proc.returncode == 0 and not mock.errors and mock.count == 2
                 and final.get("type") == "final" and final.get("text") == MARKER and unchanged)
    payload, facts = project(events, recorder.calls, recorder.start, time.time_ns(), proc.returncode,
                             validated, "a"*40, mode="bounded", mock=True)
    spans = payload["resourceSpans"][0]["scopeSpans"][0]["spans"]
    names = sorted(s["name"] for s in spans)
    if not (validated and facts["completed"] and facts["correlated"] and facts["tool_results"] == 1
            and "tool."+NAME in names):
        print("diagnostic", proc.returncode, mock.count, mock.errors, names, proc.stderr[-1200:], file=sys.stderr)
        raise ValueError("native graph contract failed")
    return {"mock": True, "facts": facts, "db_unchanged": unchanged, "span_names": names, "evidence": mock.receipt}


if __name__ == "__main__":
    print(json.dumps(run(str(Path(sys.argv[1]).resolve())), sort_keys=True))
