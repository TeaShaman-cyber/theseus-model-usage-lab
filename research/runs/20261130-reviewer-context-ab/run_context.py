"""Fixed target-only paired calibration. Explicit four-cell authorization in issue #30."""
import json
from pathlib import Path
import subprocess
import sys
import time

from provider_experiment import prepare_context, run, source, digest
from reviewer_telemetry import Recorder, finish_attempt
from test_packet import witness

ROOT = Path(__file__).resolve().parent
HEAD = "fc3130b283b1f50291e1967795835633391e864f"


def save(path, row):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(row, indent=2, sort_keys=True, allow_nan=False)+"\n")
    tmp.replace(path)


def fixture_rows():
    rows = []
    gold = {}
    for case in ("a", "b"):
        code = source(case)
        verdicts = []
        for value in (True, False):
            try:
                witness(code, value)
                verdicts.append("accepted")
            except AssertionError:
                verdicts.append("rejected")
        if verdicts != (["accepted"]*2 if case=="a" else ["rejected"]*2):
            raise ValueError("witness mismatch")
        gold[case] = verdicts
        for line_no, text in enumerate(code.splitlines(),1):
            rows.append({"case":case,"line_no":line_no,"text":text,"source_sha256":digest(code)})
    return rows, gold


def preflight():
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    if head != HEAD:
        raise ValueError("unexpected source revision")
    rows, gold = fixture_rows()
    (ROOT/"fixture.ndjson").write_text("".join(json.dumps(r)+"\n" for r in rows))
    query = """SELECT "case", source_sha256, string_agg(text, chr(10) ORDER BY line_no) AS excerpt
        FROM read_json_auto('fixture.ndjson') WHERE line_no BETWEEN 54 AND 60
        GROUP BY "case", source_sha256 ORDER BY "case" """
    (ROOT/"selection.sql").write_text(query+"\n")
    results = json.loads(subprocess.check_output(["duckdb","-batch","-bail","-json",":memory:","-c",query],cwd=ROOT,text=True))
    plan = []
    for r in results:
        case = r["case"]
        selected = prepare_context(case,"selected")
        if r["source_sha256"] != selected.source_sha or r["excerpt"] != selected.code:
            raise ValueError("SQL evidence mismatch")
        for evidence in ("full","selected"):
            v = prepare_context(case,evidence)
            plan.append({"case":case,"evidence":evidence,"source_sha256":v.source_sha,
                "evidence_sha256":v.evidence_sha,"prompt_sha256":digest(v.prompt),
                "lines":len(v.code.splitlines()),"prompt_chars":len(v.prompt),"cap":v.cap})
    if len(plan)!=4:
        raise ValueError("plan must contain four cells")
    save(ROOT/"plan.json",{"head":HEAD,"cells":plan,"witness":gold,
        "max_calls":4,"provider":"deepinfra","scope":"PUBLICATION_SAFE","no_retries":True})
    print(json.dumps({"cells":plan,"witness":gold}))


def execute(case,evidence):
    v = prepare_context(case,evidence)
    plan = json.loads((ROOT/"plan.json").read_text())
    actual = [r for r in plan["cells"] if (r["case"],r["evidence"])==(case,evidence)]
    if len(actual)!=1 or actual[0]["prompt_sha256"]!=digest(v.prompt):
        raise ValueError("unregistered cell")
    execution_head = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    if case != "b" or execution_head != "2bd467e2f76a9440978df73e8a0cfc2ca3b44949":
        raise ValueError("remaining cells only, exact fixed parser head")
    marker = ROOT/f"{case}-{evidence}.started"
    with marker.open("x") as f:
        f.write(str(time.time_ns())+"\n")
    rec = Recorder()
    row,call = run(v,authorized=True)
    row["execution_head"] = execution_head
    path=ROOT/f"{case}-{evidence}.json"
    save(path,row)
    rec.calls.append(call)
    row["telemetry"]=finish_attempt(rec,row,mode="direct",scope="PUBLICATION_SAFE")
    save(path,row)
    print(json.dumps(row))


if __name__=="__main__":
    if sys.argv[1:]==["plan"]:
        preflight()
    elif len(sys.argv)==3:
        execute(*sys.argv[1:])
    else:
        raise SystemExit(2)
