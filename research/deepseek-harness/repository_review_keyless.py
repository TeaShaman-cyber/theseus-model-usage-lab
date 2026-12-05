"""Actual native read/search loop with a scripted provider; no inference."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading

from repository_relay import RepositoryBudget, repository_server, REQUEST_BYTES, NANO_MODEL, nanogpt_messages
from repository_review import assess, continuation, observed_reads, revision_task, review_profile
from reviewer_telemetry import Recorder, native_completed, tool_facts
from smoke import MODEL, check_result, git, serve
from provider_experiment import MODEL as PROVIDER_MODEL
from wire_debug import encoded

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
    def __init__(self, case, *, long_reasoning=False, provider_model=PROVIDER_MODEL):
        self.case = case
        self.long_reasoning = long_reasoning
        self.provider_model = provider_model
        self.reasoning_field = "reasoning" if provider_model == NANO_MODEL else "reasoning_content"
        self.provider_digests = []
        self.count = 0
        self.errors = []
        self.observed = {}
        self.reasoning_retained = []
        self.prior_reasoning_retained = None
        self.assignment = None

    def reasoning(self, index):
        marker = THINKING+f" {index}"
        if self.long_reasoning and index == 0:
            return marker + "x" * (254625-len(marker))
        return marker

    def native_view(self, body):
        if self.long_reasoning:
            if body.get("model") != self.provider_model or "thinking" in body:
                raise ValueError("unexpected provider translation")
            self.provider_digests.append(hashlib.sha256(encoded(body)).hexdigest())
            body = {**body,"model":MODEL,"thinking":{"type":"enabled"}}
        return body

    def next(self, body):
        body = self.native_view(body)
        index = self.count
        if index == 0 and not any(
            m.get("role") == "user" and m.get("content") == self.assignment
            for m in body["messages"]
        ):
            raise ValueError("pinned diff assignment absent from model-facing request")
        names = {t["function"]["name"] for t in body.get("tools", [])}
        if (body.get("model") != MODEL or body.get("reasoning_effort") != "low"
                or body.get("thinking") != {"type":"enabled"}
                or body.get("max_tokens") != CAP
                or not {"read","grep","glob"} <= names
                or names & {"write","edit","apply_patch","bash"}):
            raise ValueError("unexpected native profile")
        self.count += 1
        if self.case != "explore" and index == 0:
            return {self.reasoning_field: THINKING+" early",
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
            _, _, marker = STEPS[index-1]
            check_result(body["messages"], f"review_{index}", marker)
            self.observed = observed_reads(body["messages"], SOURCES)
            # Check the model-facing history, not just the native event log.
            history = [m.get("reasoning_content") for m in body["messages"]
                       if m.get("role") == "assistant"]
            self.reasoning_retained.append(all(
                self.reasoning(n) in history for n in range(index)))
        if index == len(STEPS):
            return {"content":json.dumps({"findings":[FINDING],"unresolved":[]})}, "stop"
        tool,args,_ = STEPS[index]
        return {self.reasoning_field:self.reasoning(index),
                "tool_calls":[{"index":0,"id":f"review_{index+1}","type":"function",
                    "function":{"name":tool,"arguments":json.dumps(args)}}]}, "tool_calls"


def resume_review(rec, proc, mock, args, repo):
    if not native_completed(rec.events, proc.returncode, True):
        raise ValueError("initial native session failed")
    initial = assess(rec.events[-1][1]["text"], SOURCES, {TARGET}, mock.observed)
    session = rec.events[0][1]["sessionId"]
    prompt = continuation(initial)
    if initial["coverage"] != "PARTIAL" or prompt is None:
        raise ValueError("expected observable evidence gap")
    # Deliberate continuation, not a transport retry.
    rec.events.clear()
    rec.calls.clear()
    proc = rec.run([*args, "--session-id", session, prompt], cwd=repo,
                   env={"PATH": os.environ["PATH"]}, timeout=100)
    same_session = bool(rec.events and rec.events[0][1].get("sessionId") == session)
    if not same_session or mock.prior_reasoning_retained is not True:
        raise ValueError("native session identity or reasoning history lost")
    return proc, initial["coverage"], same_session


def resume_after_spend(rec,proc,mock,budget,args,repo):
    if (proc.returncode == 0 or mock.count != 2 or len(budget.requests) != 2
            or budget.stop_reason != "estimated_spend_threshold"):
        raise ValueError("expected local spend stop after two provider responses")
    session=rec.events[0][1]["sessionId"]
    # Synthetic supervisor explicitly authorizes a larger allowance.
    # No previously sent request is retried and all old custody is retained.
    budget.estimated_usd_limit=.02
    budget.failed=False
    budget.stop_reason=None
    rec.events.clear()
    rec.calls.clear()
    proc=rec.run([*args,"--session-id",session,
                  "Continue the same review using the evidence already gathered."],
                 cwd=repo,env={"PATH":os.environ["PATH"]},timeout=100)
    same_session=bool(rec.events and rec.events[0][1].get("sessionId")==session)
    if not same_session:
        raise ValueError("resume changed session identity")
    return proc,"INCOMPLETE",same_session


def result(case, mock, rec, proc, unchanged, first_coverage, same_session):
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


def run(binary, case, *, through_relay=False, provider="deepinfra"):
    if provider != "deepinfra" and (provider != "nanogpt" or not through_relay or case != "explore"):
        raise ValueError("unsupported keyless provider control")
    mock = Mock("explore" if case == "spend_resume" else case,long_reasoning=through_relay,
                provider_model=NANO_MODEL if provider == "nanogpt" else PROVIDER_MODEL)
    rec = Recorder()
    with tempfile.TemporaryDirectory(prefix="dsh-repository-review-") as tmp:
        root = Path(tmp)
        root.chmod(0o755)
        repo = root/"repo"
        repo.mkdir(mode=0o755)
        source_repo = root/"source"
        source_repo.mkdir()
        git(source_repo, "init", "-q")
        git(source_repo, "config", "user.email", "fixture@example.invalid")
        git(source_repo, "config", "user.name", "Fixture")
        for name, source in SOURCES.items():
            (source_repo/name).write_text(source)
        (source_repo/TARGET).write_text(SOURCES[TARGET].replace("a - b", "a + b"))
        git(source_repo, "add", ".")
        git(source_repo, "commit", "-qm", "base")
        base = git(source_repo, "rev-parse", "HEAD").strip()
        (source_repo/TARGET).write_text(SOURCES[TARGET])
        git(source_repo, "commit", "-qam", "head")
        head = git(source_repo, "rev-parse", "HEAD").strip()
        mock.assignment = revision_task(source_repo, base, head, max_diff_bytes=4096)
        for name, source in SOURCES.items():
            pinned = git(source_repo, "show", head+":"+name)
            if pinned != source:
                raise ValueError("fixture head mismatch")
            (repo/name).write_text(pinned)
            (repo/name).chmod(0o444)
        home = root/"home"
        home.mkdir(mode=0o700)
        subprocess.run(["sudo","-n","chown","nobody",str(home)],check=True)
        upstream = serve(mock,None if through_relay else rec,request_limit=REQUEST_BYTES,
                         estimated_cost=0 if provider=="nanogpt" else .001 if case=="spend_resume" else None)
        if through_relay:
            custody = root/"custody"
            custody.mkdir(mode=0o700)
            budget = RepositoryBudget(rec,output_cap=CAP,
                                      estimated_usd_limit=.002 if case=="spend_resume" else None,
                                      provider=provider)
            server = repository_server(budget,custody,
                                       mock_port=upstream.server_port,repo=repo)
        else:
            server = upstream
        servers = [upstream,server] if through_relay else [server]
        threads = [threading.Thread(target=item.serve_forever,daemon=True) for item in servers]
        for thread in threads:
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
            proc = rec.run([*args,mock.assignment],cwd=repo,
                           env={"PATH":os.environ["PATH"]},timeout=100)
            if case == "resume":
                proc, first_coverage, same_session = resume_review(rec, proc, mock, args, repo)
            if case == "spend_resume":
                proc, first_coverage, same_session = resume_after_spend(rec,proc,mock,budget,args,repo)
        finally:
            for item,thread in zip(servers,threads):
                item.shutdown()
                item.server_close()
                thread.join(3)
            subprocess.run(["sudo","-n","rm","-rf","--",str(home)],check=True)
        unchanged = all((repo/path).read_text()==source for path,source in SOURCES.items())
        receipt = result(case, mock, rec, proc, unchanged, first_coverage, same_session)
        receipt.update(base=base, head=head, diff_assignment_delivered=True)
        if through_relay:
            receipt.update(check_custody(custody,mock.provider_digests,provider=provider))
        return receipt


def check_custody(custody, expected, *, provider="deepinfra"):
    delivered = []
    sizes = []
    finals = 0
    for turn in custody.iterdir():
        native = (turn/"native-request.json").read_bytes()
        wire = (turn/"provider-request.json").read_bytes()
        response = (turn/"provider-response.sse").read_bytes()
        marker = json.loads((turn/"dispatch-reservation.json").read_bytes())
        terminal = json.loads((turn/"wire-terminal.json").read_bytes())
        if (marker["wire_sha256"] != hashlib.sha256(wire).hexdigest()
                or terminal["response_sha256"] != hashlib.sha256(response).hexdigest()
                or terminal["bytes"] != len(response) or terminal["truncated"]
                or not terminal["stream_done"] or terminal["downstream_delivery"] != "WRITTEN"):
            raise ValueError("turn custody mismatch")
        expected_messages = json.loads(native)["messages"]
        if provider == "nanogpt":
            expected_messages = nanogpt_messages(expected_messages)
        if expected_messages != json.loads(wire)["messages"]:
            raise ValueError("history changed by relay")
        delivered.append(hashlib.sha256(encoded(json.loads(wire))).hexdigest())
        sizes.append(len(wire))
        final = turn/"provider-final.json"
        if final.exists():
            receipt = json.loads(final.read_bytes())
            if receipt["dispatch_sha256"] != hashlib.sha256((turn/"dispatch-reservation.json").read_bytes()).hexdigest():
                raise ValueError("final binding mismatch")
            finals += 1
    if sorted(delivered) != sorted(expected) or max(sizes) <= 65536 or finals != 1:
        raise ValueError("large-history control failed")
    return {"relay_turns":len(sizes),"max_request_bytes":max(sizes),"final_receipts":finals,
            "exact_custody":True,"synthetic_reasoning_chars":254625}


if __name__=="__main__":
    binary = str(Path(sys.argv[1]).resolve(strict=True))
    print(json.dumps([run(binary,case) for case in ("early","explore","resume")]+
                     [run(binary,"explore",through_relay=True),
                      run(binary,"spend_resume",through_relay=True)],sort_keys=True))
