"""Actual native read/search loop with a scripted provider; no inference."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading

from repository_review import TASK, assess, read_lines, review_profile
from reviewer_telemetry import Recorder, native_completed, tool_facts
from smoke import MODEL, check_result, serve

SOURCES = {
    "module.py": "def add(a, b):\n    return a - b\n",
    "test_module.py": "from module import add\nassert add(2, 3) == 5\n",
    "README.md": "# Arithmetic\nadd(a, b) returns the sum of its arguments.\n",
}
STEPS = (
    ("glob", {"pattern":"**/*.py"}, "module.py"),
    ("grep", {"pattern":"add", "path":".", "include":"*.py"}, "test_module.py"),
    ("read", {"file_path":"module.py"}, "return a - b"),
    ("read", {"file_path":"test_module.py"}, "assert add(2, 3) == 5"),
    ("read", {"file_path":"README.md"}, "returns the sum"),
)
THINKING = "Synthetic reasoning continuity marker."
FINDING = {"path":"module.py","line":2,"quote":"    return a - b",
           "trigger":"add(2, 3)","expected":"5","observed":"-1"}


class Mock:
    def __init__(self, early):
        self.early = early
        self.count = 0
        self.errors = []
        self.observed = {}
        self.reasoning_retained = []

    def next(self, body):
        index = self.count
        names = {t["function"]["name"] for t in body.get("tools", [])}
        if (body.get("model") != MODEL or body.get("reasoning_effort") != "low"
                or body.get("thinking") != {"type":"enabled"}
                or body.get("max_tokens") != 65536
                or not {"read","grep","glob"} <= names
                or names & {"write","edit","apply_patch","bash"}):
            raise ValueError("unexpected native profile")
        self.count += 1
        if self.early:
            if index:
                raise ValueError("unexpected early-case turn")
            return {"content":json.dumps({"findings":[],"unresolved":[]})}, "stop"
        if index:
            tool, args, marker = STEPS[index-1]
            result = check_result(body["messages"], f"review_{index}", marker)
            if tool == "read":
                path = args["file_path"]
                self.observed.setdefault(path, set()).update(read_lines(result,SOURCES[path]))
            # Check the model-facing history, not just the native event log.
            self.reasoning_retained.append(any(
                m.get("role") == "assistant" and THINKING in (m.get("reasoning_content") or "")
                for m in body["messages"]))
        if index == len(STEPS):
            return {"content":json.dumps({"findings":[FINDING],"unresolved":[]})}, "stop"
        tool,args,_ = STEPS[index]
        return {"reasoning_content":THINKING,
                "tool_calls":[{"index":0,"id":f"review_{index+1}","type":"function",
                    "function":{"name":tool,"arguments":json.dumps(args)}}]}, "tool_calls"


def run(binary, early):
    mock = Mock(early)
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
        patch.write_text(review_profile(server.server_port))
        patch.chmod(0o644)
        node = shutil.which("node")
        env = {"PATH":str(Path(node).parent)+":/usr/bin:/bin",
               "HOME":str(home),"DSH_HOME":str(home/".dsh"),
               "DSH_MOCK_KEY":"loopback-only","LANG":"C.UTF-8",
               "DSH_PERMISSION_MODE":"read-only","DSH_TELEMETRY_MODE":"DISABLED","CI":"true"}
        try:
            proc = rec.run(["sudo","-n","-u","nobody","--","env","-i",
                *[f"{k}={v}" for k,v in env.items()],binary,"headless",
                "--patch",str(patch),"--json","--permission-mode","read-only",
                "--approval-policy","never",TASK+"\nReview module.py."],
                cwd=repo,env={"PATH":os.environ["PATH"]},timeout=100)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(3)
            subprocess.run(["sudo","-n","rm","-rf","--",str(home)],check=True)
        unchanged = all((repo/path).read_text()==source for path,source in SOURCES.items())
        final = rec.events[-1][1] if rec.events else {}
        if mock.errors or not native_completed(rec.events,proc.returncode,True):
            raise ValueError(f"native control failed: {mock.errors}; {proc.stderr[-1200:]}")
        review = assess(final.get("text",""),SOURCES,{"module.py"},mock.observed)
        facts = tool_facts(rec.events,rec.calls)
        if not (unchanged and facts["correlated"]):
            raise ValueError("tool loop or source integrity failed")
        expected = "PARTIAL" if early else "TARGET_READ"
        if review["coverage"] != expected:
            raise ValueError(f"unexpected coverage: {review}")
        if not early and (review["findings"] != [FINDING]
                          or set(mock.observed)!=set(SOURCES)
                          or any(mock.observed[path]!=set(range(1,len(source.splitlines())+1))
                                 for path,source in SOURCES.items())):
            raise ValueError("repository evidence missing")
        return {"case":"early" if early else "explore","native_exit":proc.returncode,
                "request_count":mock.count,"coverage":review["coverage"],
                "observed":{k:sorted(v) for k,v in mock.observed.items()},
                "unread_target_lines":review["unread_target_lines"],
                "findings":len(review["findings"]),"reasoning_retained":mock.reasoning_retained,
                "tool_facts":facts,"source_unchanged":unchanged}


if __name__=="__main__":
    print(json.dumps([run(sys.argv[1],early) for early in (True,False)],sort_keys=True))
