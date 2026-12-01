"""Actual native read/search loop with a scripted provider; no inference."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading

from repository_review import TASK, assess, continuation, read_lines, review_profile
from reviewer_telemetry import Recorder, native_completed, tool_facts
from smoke import MODEL, check_result, serve

TARGET = "module.py"
TEST_FILE = "test_module.py"
CAP = 65536  # Existing successful paid arm; mock does not consume tokens.
SOURCES = {
    TARGET: "def add(a, b):\n    return a - b\n",
    TEST_FILE: "from module import add\nassert add(2, 3) == 5\n",
    "README.md": "# Arithmetic\nadd(a, b) returns the sum of its arguments.\n",
}
STEPS = (
    ("glob", {"pattern":"**/*.py"}, TARGET),
    ("grep", {"pattern":"add", "path":".", "include":"*.py"}, TEST_FILE),
    ("read", {"file_path":TARGET}, "return a - b"),
    ("read", {"file_path":TEST_FILE}, "assert add(2, 3) == 5"),
    ("read", {"file_path":"README.md"}, "returns the sum"),
)
THINKING = "Synthetic reasoning continuity marker."
FINDING = {"path":TARGET,"line":2,"quote":"    return a - b",
           "trigger":"add(2, 3)","expected":"5","observed":"-1"}


class Mock:
    def __init__(self, case):
        self.case = case
        self.count = 0
        self.errors = []
        self.observed = {}
        self.reasoning_retained = []
        self.prior_reasoning_retained = None

    def next(self, body):
        index = self.count
        names = {t["function"]["name"] for t in body.get("tools", [])}
        if (body.get("model") != MODEL or body.get("reasoning_effort") != "low"
                or body.get("thinking") != {"type":"enabled"}
                or body.get("max_tokens") != CAP
                or not {"read","grep","glob"} <= names
                or names & {"write","edit","apply_patch","bash"}):
            raise ValueError("unexpected native profile")
        self.count += 1
        if self.case != "explore" and index == 0:
            return {"reasoning_content": THINKING+" early",
                    "content":json.dumps({"findings":[],"unresolved":[]})}, "stop"
        if self.case == "early":
            raise ValueError("unexpected early-case turn")
        if self.case == "resume":
            index -= 1
            if index == 0:
                self.prior_reasoning_retained = any(
                    m.get("reasoning_content")==THINKING+" early"
                    for m in body["messages"] if m.get("role")=="assistant")
            if index == 0 and not any(
                "following original source lines" in str(m.get("content"))
                for m in body["messages"] if m.get("role")=="user"):
                raise ValueError("missing targeted continuation")
        if index:
            tool, args, marker = STEPS[index-1]
            result = check_result(body["messages"], f"review_{index}", marker)
            if tool == "read":
                path = args["file_path"]
                self.observed.setdefault(path, set()).update(read_lines(result,SOURCES[path]))
            # Check the model-facing history, not just the native event log.
            history = [m.get("reasoning_content") for m in body["messages"]
                       if m.get("role") == "assistant"]
            self.reasoning_retained.append(all(
                THINKING+f" {n}" in history for n in range(index)))
        if index == len(STEPS):
            return {"content":json.dumps({"findings":[FINDING],"unresolved":[]})}, "stop"
        tool,args,_ = STEPS[index]
        return {"reasoning_content":THINKING+f" {index}",
                "tool_calls":[{"index":0,"id":f"review_{index+1}","type":"function",
                    "function":{"name":tool,"arguments":json.dumps(args)}}]}, "tool_calls"


def run(binary, case):
    mock = Mock(case)
    rec = Recorder()
    with tempfile.TemporaryDirectory(prefix="dsh-repository-review-") as tmp:
        root = Path(tmp)
        root.chmod(0o755)
        repo = root/"repo"
        repo.mkdir(mode=0o755)
        for name, source in SOURCES.items():
            (repo/name).write_text(source)
            (repo/name).chmod(0o444)
        home = root/"home"
        home.mkdir(mode=0o700)
        subprocess.run(["sudo","-n","chown","nobody",str(home)],check=True)
        server = serve(mock,rec)
        thread = threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        patch = root/"review.patch.yml"
        patch.write_text(review_profile(server.server_port, output_cap=CAP))
        patch.chmod(0o644)
        node = shutil.which("node")
        env = {"PATH":str(Path(node).parent)+":/usr/bin:/bin",
               "HOME":str(home),"DSH_HOME":str(home/".dsh"),
               "DSH_MOCK_KEY":"loopback-only","LANG":"C.UTF-8",
               "DSH_PERMISSION_MODE":"read-only","DSH_TELEMETRY_MODE":"DISABLED","CI":"true"}
        args = ["sudo","-n","-u","nobody","--","env","-i",
                *[f"{k}={v}" for k,v in env.items()],binary,"headless",
                "--patch",str(patch),"--json","--permission-mode","read-only",
                "--approval-policy","never"]
        first_coverage = None
        same_session = None
        try:
            proc = rec.run([*args,TASK+"\nReview module.py."],cwd=repo,
                           env={"PATH":os.environ["PATH"]},timeout=100)
            if case == "resume":
                if not native_completed(rec.events,proc.returncode,True):
                    raise ValueError("initial native session failed")
                initial = assess(rec.events[-1][1]["text"],SOURCES,{TARGET},mock.observed)
                first_coverage = initial["coverage"]
                session = rec.events[0][1]["sessionId"]
                prompt = continuation(initial)
                if first_coverage != "PARTIAL" or prompt is None:
                    raise ValueError("expected observable evidence gap")
                # Deliberate continuation, not a transport retry.
                # Compare only new events/calls.
                rec.events.clear()
                rec.calls.clear()
                proc = rec.run([*args,"--session-id",session,prompt],cwd=repo,
                               env={"PATH":os.environ["PATH"]},timeout=100)
                same_session = bool(rec.events and rec.events[0][1].get("sessionId")==session)
                if not same_session:
                    raise ValueError("native session identity changed")
        finally:
            server.shutdown()
            server.server_close()
            thread.join(3)
            subprocess.run(["sudo","-n","rm","-rf","--",str(home)],check=True)
        unchanged = all((repo/path).read_text()==source for path,source in SOURCES.items())
        final = rec.events[-1][1] if rec.events else {}
        if mock.errors or not native_completed(rec.events,proc.returncode,True):
            raise ValueError(f"native control failed: {mock.errors}; {proc.stderr[-1200:]}")
        review = assess(final.get("text",""),SOURCES,{TARGET},mock.observed)
        facts = tool_facts(rec.events,rec.calls)
        if not (unchanged and facts["correlated"]):
            raise ValueError("tool loop or source integrity failed")
        expected = "PARTIAL" if case == "early" else "TARGET_READ"
        if review["coverage"] != expected:
            raise ValueError(f"unexpected coverage: {review}")
        if case != "early" and (review["findings"] != [FINDING]
                          or set(mock.observed)!=set(SOURCES)
                          or any(mock.observed[path]!=set(range(1,len(source.splitlines())+1))
                                 for path,source in SOURCES.items())):
            raise ValueError("repository evidence missing")
        if case != "early" and (len(mock.reasoning_retained)!=len(STEPS)
                                or not all(mock.reasoning_retained)):
            raise ValueError("tool-turn reasoning history lost")
        return {"case":case,"prior_reasoning_retained":mock.prior_reasoning_retained,"initial_coverage":first_coverage,"same_session":same_session,"native_exit":proc.returncode,
                "request_count":mock.count,"coverage":review["coverage"],
                "observed":{k:sorted(v) for k,v in mock.observed.items()},
                "unread_target_lines":review["unread_target_lines"],
                "findings":len(review["findings"]),"reasoning_retained":mock.reasoning_retained,
                "tool_facts":facts,"source_unchanged":unchanged}


if __name__=="__main__":
    binary = str(Path(sys.argv[1]).resolve(strict=True))
    print(json.dumps([run(binary,case) for case in ("early","explore","resume")],sort_keys=True))
