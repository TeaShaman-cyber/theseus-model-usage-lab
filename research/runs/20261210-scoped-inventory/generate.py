"""Reused document calibration; vary only inventory metadata."""
import copy
import hashlib
import json
from pathlib import Path
from scoped import project, verify

def enc(v):
    return json.dumps(v,ensure_ascii=False,separators=(",",":")).encode()
def main():
    old=json.loads(Path("../20261210-document-coverage/plan.json").read_text())
    rows=old["inventory"]
    fixtures=[]
    for f in old["fixtures"]:
        packet=project(rows,f["scopes"],["rate","usage"])
        assert verify(rows,f["scopes"],["rate","usage"],packet)
        assert [r["id"] for r in packet["records"] if r["available"]]==f["document_ids"]["selected"]
        base=copy.deepcopy(f["requests"]["selected"])
        system=base["messages"][0]["content"]
        before="The supplied inventory is declared complete for this exercise."
        assert system.count(before)==1
        base["messages"][0]["content"]=system.replace(before,
          "The supplied inventory is complete for the declared candidate halls and required rate and usage roles. Other records may be present. The coverage field reports source availability, not agreement between documents.")
        user=base["messages"][1]["content"]
        a,b=user.split("\nComplete source inventory: ",1)
        manifest,bodies=b.split("\nSupplied document bodies:\n",1)
        assert json.loads(manifest)==rows
        arms={}
        for arm in ("full","scoped"):
            payload=copy.deepcopy(base)
            envelope=copy.deepcopy(packet)
            if arm=="full":envelope["records"]=rows
            payload["messages"][1]["content"]=a+"\nSource inventory: "+enc(envelope).decode()+"\nSupplied document bodies:\n"+bodies
            arms[arm]=payload
        assert arms["full"]["messages"][0]==arms["scoped"]["messages"][0]
        assert arms["full"]["messages"][1]["content"].split("\nSupplied document bodies:\n")[1]==arms["scoped"]["messages"][1]["content"].split("\nSupplied document bodies:\n")[1]
        fixtures.append(dict(case=f["case"],order=["full","scoped"] if f["order"][0]=="full" else ["scoped","full"],expected=f["expected"],
          scopes=f["scopes"],coverage=packet["coverage"],record_counts={"full":len(rows),"scoped":len(packet["records"])},
          metadata_bytes={"full":len(enc(dict(packet,records=rows))),"scoped":len(enc(packet))},
          requests=arms,request_sha256={k:hashlib.sha256(enc(v)).hexdigest() for k,v in arms.items()}))
    plan=dict(schema="scoped-inventory-calibration-v1",inventory=rows,fixtures=fixtures,max_attempts=8)
    with Path("plan.json").open("x") as f:json.dump(plan,f,indent=2,ensure_ascii=False);f.write("\n")
    print(json.dumps(dict(plan_sha256=hashlib.sha256(Path("plan.json").read_bytes()).hexdigest(),cases=[{k:f[k] for k in ("case","record_counts","metadata_bytes","expected")} for f in fixtures])))
if __name__=="__main__":main()
