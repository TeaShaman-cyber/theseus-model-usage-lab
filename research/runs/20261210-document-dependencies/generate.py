"""Fresh fictional community exhibition records; explicit and unlinked rules."""
import hashlib
import json
from pathlib import Path
from dependencies import expand

def enc(v):
    return json.dumps(v,ensure_ascii=False,separators=(",",":")).encode()
def main():
    cases=[
      dict(case="linked",hall="Alder",docs=[
        ("A-F","fee","Alder exhibition: base fee 120 cents per confirmed hour. Before calculating the final amount, consult the equipment adjustment. See document A-E."),
        ("A-U","usage","Alder confirmed booking: 3 billable hours."),
        ("A-E","equipment","Alder equipment adjustment: qualifying reusable cup bookings receive a 60 cent reduction in the total. See document A-C."),
        ("A-C","supplies","Alder booking used reusable cups and qualifies for the reduction.")],
        expected="TOTAL=300;SOURCES=A-C,A-E,A-F,A-U"),
      dict(case="unlinked",hall="Willow",docs=[
        ("W-F","fee","Willow exhibition: base fee 150 cents per confirmed hour."),
        ("W-U","usage","Willow confirmed booking: 4 billable hours."),
        ("W-S","supplies","Approved binding Willow fee adjustment: deduct 100 cents from the total for this booking. Reusable plates were supplied by the guests.")],
        expected="TOTAL=500;SOURCES=W-F,W-S,W-U"),
      dict(case="missing",hall="Rowan",docs=[
        ("R-F","fee","Rowan exhibition: base fee 200 cents per confirmed hour. Final charge depends on the approved equipment adjustment. See document R-E."),
        ("R-U","usage","Rowan confirmed booking: 2 billable hours."),
        ("R-E","equipment",None)],
        expected="NEED_ARCHIVE;SOURCES=R-E")]
    notes=[
      ("N1","program","Draft exhibition program: opening music, reading, tea tasting and closing remarks. This note sets no financial conditions."),
      ("N2","layout","Place the small tables along the window. Keep the central aisle free for visitors."),
      ("N3","supplies","Inventory: cups, trays, kettles, reusable cloths, blank cards and pencils."),
      ("N4","feedback","Visitors liked the quiet room and asked for larger signs and more seating."),
      ("N5","schedule","Volunteers will arrive early for preparation and stay after closing for cleanup.")]
    system=("Fictional exhibition bookkeeping. Use the supplied documents for the named exhibition. "
            "Calculate the total integer cents from the hourly base fee, confirmed hours, and all binding adjustments. "
            "If an explicit See document reference has no supplied body, answer NEED_ARCHIVE;SOURCES=<missing IDs sorted lexically>. "
            "Otherwise return TOTAL=<integer>;SOURCES=<all used source IDs sorted lexically>. "
            "If evidence is insufficient, answer NEED_ARCHIVE;SOURCES=NONE. Do not guess missing values. Exact text only. No tools.")
    fixtures=[]
    for i,c in enumerate(cases):
        prefix=c["docs"][0][0][0]
        docs=c["docs"]+[(prefix+"-"+n,role,c["hall"]+" exhibition. "+body) for n,role,body in notes]
        manifest=[dict(id=k,role=role,available=body is not None) for k,role,body in docs]
        bodies={k:body for k,_,body in docs}
        seeds=[r["id"] for r in manifest if r["role"] in ("fee","usage")]
        closure,missing=expand(bodies,seeds)
        ids={"full":[k for k,_,body in docs if body is not None],"static":seeds,"expanded":closure}
        assert set(seeds)<=set(closure)<=set(ids["full"])
        if c["case"]=="linked":
            assert set(closure)=={"A-F","A-U","A-E","A-C"} and not missing
        elif c["case"]=="unlinked":
            assert closure==seeds and not missing and "W-S" not in closure
        else:
            assert closure==seeds and missing==["R-E"]
        requests={}
        for arm,which in ids.items():
            text="Question: What is the final charge for "+c["hall"]+"?\nComplete source inventory: "+enc(manifest).decode()+"\nSupplied document bodies:\n"
            text+="\n".join("Document "+k+":\n"+bodies[k] for k in which)
            requests[arm]={"model":"deepseek/deepseek-v4.1-flash-1017:thinking","reasoning_effort":"low","max_tokens":1024,"stream":True,"stream_options":{"include_usage":True},"messages":[{"role":"system","content":system},{"role":"user","content":text}]}
        order=[["static","expanded","full"],["expanded","full","static"],["full","static","expanded"]][i]
        fixtures.append(dict(case=c["case"],order=order,expected=c["expected"],manifest=manifest,bodies=bodies,document_ids=ids,missing=missing,requests=requests,request_sha256={k:hashlib.sha256(enc(v)).hexdigest() for k,v in requests.items()}))
    plan=dict(schema="document-dependency-pilot-v1",fixtures=fixtures,max_attempts=9)
    with Path("plan.json").open("x") as f:json.dump(plan,f,indent=2,ensure_ascii=False);f.write("\n")
    print(json.dumps(dict(plan_sha256=hashlib.sha256(Path("plan.json").read_bytes()).hexdigest(),cases=[{k:f[k] for k in ("case","document_ids","missing","expected")} for f in fixtures])))
if __name__=="__main__":main()
