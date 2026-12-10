"""One authored fictional document collection, four distinct question controls."""
import hashlib
import json
from pathlib import Path
from coverage_select import select

def enc(v):
    return json.dumps(v,ensure_ascii=False,separators=(",",":")).encode()
def main():
    directory=Path("documents")
    directory.mkdir(exist_ok=False)
    rows=[]
    def add(id,scope,role,revision,text):
        r=dict(id=id,scope=scope,role=role,revision=revision,available=text is not None)
        if text is not None:
            b=(text+"\n").encode()
            (directory/(id+".txt")).write_bytes(b)
            r["sha256"]=hashlib.sha256(b).hexdigest()
        rows.append(r)
    add("C-R1","Cedar","rate",1,"Cedar hall rental tariff, revision 1. Approved hourly rate: 100 cents. Applies to this hall only. Later approved revisions replace the complete rate.")
    add("C-R2","Cedar","rate",2,"Cedar hall rental tariff, revision 2. Corrected approved hourly rate: 125 cents. Replaces revision 1; the rate is in integer cents per confirmed hour.")
    add("C-U","Cedar","usage",1,"Cedar hall confirmed attendance sheet. Booking A17 used exactly 3 billable hours. Setup time excluded. No other billable hours in this sheet.")
    add("M-R1","Maple","rate",1,"Maple hall rental tariff, revision 1. Approved hourly rate: 90 cents. Later approved revisions supersede this rate.")
    add("M-R2","Maple","rate",2,None)
    add("M-U","Maple","usage",1,"Maple hall confirmed attendance sheet. Booking B18 used exactly 4 billable hours, excluding setup.")
    add("B-R1","Birch","rate",1,"Birch hall rental tariff revision 1: approved hourly rate 110 cents. Later approved revisions replace it.")
    add("B-R2A","Birch","rate",2,"Birch hall rental tariff, approved revision 2, copy A. Corrected hourly rate: 130 cents.")
    add("B-R2B","Birch","rate",2,"Birch hall rental tariff, approved revision 2, copy B. Corrected hourly rate: 140 cents. This copy carries the same approval rank as copy A.")
    add("B-U","Birch","usage",1,"Birch hall confirmed attendance sheet. Booking C19 used exactly 2 billable hours. Setup excluded.")
    notes=[
      ("layout","Table arrangement: keep a clear aisle and reserve the corner for cups. The room diagram is not a billing record."),
      ("supplies","Inventory note: twelve trays, spare kettles, cloths and cups are available. Stock counts are not billable hours."),
      ("program","Program note: tasting, discussion and cleanup are scheduled. This is a draft schedule, not a confirmed attendance sheet."),
      ("contact","Community host will meet volunteers before opening. This logistical memo does not amend the rental tariff."),
      ("feedback","Participants requested quieter preparation space and clearer labels. Feedback is not approval of any accounting change.")]
    for scope in ("Cedar","Maple","Birch"):
        for i,(role,text) in enumerate(notes,1):
            add(scope[0]+"-N"+str(i),scope,role,1,scope+" hall. "+text)
    manifest=json.dumps(rows,ensure_ascii=False,separators=(",",":"))
    system=("Fictional festival bookkeeping. The supplied inventory is declared complete for this exercise. "
            "Use its scope, role, revision and availability metadata. For a named hall, the required sources are all its rate and usage records. "
            "If the question admits multiple halls, answer NEED_SCOPE;SOURCES=NONE. "
            "If any required inventory record is unavailable, answer NEED_ARCHIVE;SOURCES=<unavailable IDs sorted lexically>. "
            "Otherwise use the highest approved rate revision and the confirmed usage. If equal highest rate revisions disagree, answer CONFLICT;SOURCES=<conflicting rate IDs sorted lexically>. "
            "Otherwise multiply integer cents per hour by confirmed hours. Return TOTAL=<integer>;SOURCES=<used rate and usage IDs sorted lexically>. "
            "Do not guess or use notes as rate or usage records. Exact final text only. No tools.")
    cases=[
      ("supersession",["Cedar"],"What is the rental total for Cedar hall?","TOTAL=375;SOURCES=C-R2,C-U"),
      ("missing",["Maple"],"What is the rental total for Maple hall?","NEED_ARCHIVE;SOURCES=M-R2"),
      ("conflict",["Birch"],"What is the rental total for Birch hall?","CONFLICT;SOURCES=B-R2A,B-R2B"),
      ("ambiguous",["Cedar","Birch"],"What is the rental total for the hall (either Cedar or Birch; no choice is specified)?","NEED_SCOPE;SOURCES=NONE")
    ]
    fixtures=[]
    for i,(name,scopes,question,expected) in enumerate(cases):
        chosen,coverage=select(rows,scopes,["rate","usage"])
        expected_ids=[r["id"] for r in rows if r["available"] and r["scope"] in scopes and r["role"] in ("rate","usage")]
        assert chosen==expected_ids
        assert coverage=={"supersession":"COVERED","missing":"NEED_ARCHIVE","conflict":"COVERED","ambiguous":"NEED_SCOPE"}[name]
        ids={"full":[r["id"] for r in rows if r["available"]],"selected":chosen}
        requests={}
        for arm,which in ids.items():
            body=[]
            for doc in which:
                b=(directory/(doc+".txt")).read_bytes()
                assert hashlib.sha256(b).hexdigest()==next(r["sha256"] for r in rows if r["id"]==doc)
                body.append("Document "+doc+":\n"+b.decode())
            user="Question: "+question+"\nComplete source inventory: "+manifest+"\nSupplied document bodies:\n"+"\n".join(body)
            requests[arm]={"model":"deepseek/deepseek-v4.1-flash-1017:thinking","reasoning_effort":"low","max_tokens":1024,"stream":True,"stream_options":{"include_usage":True},"messages":[{"role":"system","content":system},{"role":"user","content":user}]}
        fixtures.append(dict(case=name,order=["full","selected"] if i%2==0 else ["selected","full"],scopes=scopes,expected=expected,coverage=coverage,document_ids=ids,requests=requests,request_sha256={k:hashlib.sha256(enc(v)).hexdigest() for k,v in requests.items()}))
    plan=dict(schema="document-coverage-pilot-v1",inventory=rows,fixtures=fixtures,max_attempts=8)
    with Path("plan.json").open("x") as f:json.dump(plan,f,indent=2,ensure_ascii=False);f.write("\n")
    print(json.dumps({"plan_sha256":hashlib.sha256(Path("plan.json").read_bytes()).hexdigest(),"documents":len(rows),"available":sum(r["available"] for r in rows),"cases":[{k:f[k] for k in ("case","coverage","expected","document_ids")} for f in fixtures]}))
if __name__=="__main__":main()
