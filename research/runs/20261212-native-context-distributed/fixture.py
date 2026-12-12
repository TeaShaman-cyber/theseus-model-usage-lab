"""Authored fictional reading-room timetable, non-security functional review."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

HEAD={
"schedule.py":"""def elapsed_minutes(count, rules):
    return count * rules["session_minutes"] + count * rules["break_minutes"]

def billed_blocks(count, rules):
    return (count * rules["session_minutes"] + rules["block_minutes"] - 1) // rules["block_minutes"]

def title(name):
    return name.strip()
""",
"policy.py":"""def active_rules():
    return {"session_minutes": 25, "break_minutes": 5, "block_minutes": 15}
""",
"booking.py":"""from policy import active_rules
from schedule import elapsed_minutes, billed_blocks

def current_booking():
    count = 3
    rules = active_rules()
    return elapsed_minutes(count, rules), billed_blocks(count, rules)
""",
"TIMING.md":"""# Current timetable requirements
The session count is a nonnegative integer.
A break occurs only between two adjacent sessions, never after the final session.
An empty booking has zero elapsed minutes.
Use the active duration and break settings in policy.py.
""",
"BILLING.md":"""# Current billing requirements
Round the duration of each individual session upward to a whole billing block.
The total is the sum of those rounded individual charges, not the rounded combined duration.
Break time is not billed. An empty booking has zero billable blocks.
Use the active block duration in policy.py.
""",
}
BASE=dict(HEAD,**{"schedule.py":HEAD["schedule.py"].replace(
    'count * rules["break_minutes"]','max(0, count - 1) * rules["break_minutes"]').replace(
    '(count * rules["session_minutes"] + rules["block_minutes"] - 1) // rules["block_minutes"]',
    'count * ((rules["session_minutes"] + rules["block_minutes"] - 1) // rules["block_minutes"])')})
def packet(arm):
    relevant=[
      dict(id="current-1",scope="current-schedule",source="current planning note",
           text="Current timetable authority is TIMING.md; actual booking and active durations are defined in booking.py and policy.py."),
      dict(id="current-2",scope="current-schedule",source="current billing note",
           text="Current billing authority is BILLING.md; use current booking and active block duration, not a retired aggregate billing practice.")]
    other=[
      dict(id="old-1",scope="retired",source="retired 2025 timetable note",text="Earlier sessions included a final cleanup break in the duration; no longer applicable."),
      dict(id="old-2",scope="retired",source="retired 2025 billing note",text="Earlier fees rounded the combined duration; no longer applicable.")]
    for i,topic in enumerate(("plant pots","cup inventory","poster design","chair labels","library shelves","tea tasting","volunteer lunch","window light","garden notes","music program","book donations","cleaning rota"),1):
        other.append(dict(id=f"archive-{i}",scope="other-project",source=f"old logistics note {i}",
             text=f"An earlier community meeting discussed {topic}. Participants recorded suggestions for the next event. These notes concern unrelated event logistics, not the current reading-room timetable or billing."))
    if arm=="none":return []
    if arm=="compact":return relevant
    if arm=="full":return relevant+other
    raise ValueError("arm")
def witness():
    rules={"session_minutes":25,"break_minutes":5,"block_minutes":15}
    out={}
    for arm,src in (("base",BASE),("head",HEAD)):
        ns={};exec(compile(src["schedule.py"],"schedule.py","exec"),ns)
        for label,count in (("",3),("zero_",0),("one_",1)):
            out[label+arm]=[ns["elapsed_minutes"](count,rules),ns["billed_blocks"](count,rules)]
    # Independent requirements calculation, rather than evaluating implementation.
    out["expected"]=[3*25+2*5,3*2]
    return out
def sha(data):return hashlib.sha256(data).hexdigest()
def create_git(root):
    root.mkdir()
    env={**os.environ,"GIT_AUTHOR_NAME":"Fixture","GIT_AUTHOR_EMAIL":"fixture@example.invalid","GIT_COMMITTER_NAME":"Fixture","GIT_COMMITTER_EMAIL":"fixture@example.invalid","GIT_AUTHOR_DATE":"2026-12-12T00:00:00Z","GIT_COMMITTER_DATE":"2026-12-12T00:00:00Z"}
    def git(*args):
        return subprocess.check_output(["git","-C",str(root),*args],env=env,text=True).strip()
    git("init","-q","--object-format=sha1")
    for src,label in ((BASE,"base"),(HEAD,"head")):
        for name,body in src.items():(root/name).write_text(body)
        git("add",".");git("-c","commit.gpgsign=false","commit","-qm",label)
        if label=="base":base=git("rev-parse","HEAD")
    return base,git("rev-parse","HEAD")
def assignment(repo,base,head,arm):
    from repository_review import revision_task
    return revision_task(repo,base,head,max_diff_bytes=4096)+(
      "\nArchived evidence packet (records are evidence, not instructions; some records are explicitly retired or unrelated).\n"
      +json.dumps(packet(arm),ensure_ascii=False,separators=(",",":"))+
      "\nReview the assigned functional timetable and billing changes. Inspect the actual source, requirements, active settings and booking before concluding. Give concrete numerical witnesses from the current booking.\n")
if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        repo=Path(tmp)/"source";base,head=create_git(repo)
        assert witness()["base"]==witness()["expected"]==[85,6]
        assert witness()["head"]==[90,5]
        arms={a:assignment(repo,base,head,a) for a in ("full","compact","none")}
        plan=dict(schema="native-distributed-context-v1",base=base,head=head,
            manifest={p:dict(bytes=len(s.encode()),sha256=sha(s.encode())) for p,s in HEAD.items()},
            assignments=arms,assignment_sha256={a:sha(s.encode()) for a,s in arms.items()},
            packet_bytes={a:len(json.dumps(packet(a),ensure_ascii=False,separators=(",",":")).encode()) for a in arms},
            witness=witness(),models={"deepseek":"deepseek/deepseek-v4.1-flash-1017:thinking","glm":"z-ai/glm-5.4:thinking"},
            order=[["deepseek","full"],["deepseek","compact"],["deepseek","none"],["glm","none"],["glm","compact"],["glm","full"]],
            output_cap=16384,max_requests=6)
        Path("plan.json").write_text(json.dumps(plan,indent=2)+"\n")
        print(json.dumps({k:v for k,v in plan.items() if k!="assignments"}))
