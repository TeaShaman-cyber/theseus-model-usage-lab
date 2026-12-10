"""Typed evidence selection for synthetic complete replacement events."""
from projection import latest

def prefix(rows, query):
    latest(rows)  # validate sequence order of the complete supplied archive
    if len(query) not in (2,3):
        raise ValueError("invalid query")
    kind, stop = query[:2]
    if (kind=="state" and len(query)!=2) or (kind=="cancellations" and len(query)!=3):
        raise ValueError("invalid arity")
    if kind not in ("state","cancellations") or type(stop) is not int or stop<0 or stop>(rows[-1]["seq"] if rows else 0):
        raise ValueError("invalid query or checkpoint")
    return [r for r in rows if r["seq"]<=stop]

def select(rows,query):
    p=prefix(rows,query)
    if query[0]=="state":
        return latest(p)
    return [r for r in p if r["key"]==query[2]]

def oracle(rows,query):
    p=prefix(rows,query)
    if query[0]=="state":
        # Independent reverse scan, not projection implementation.
        seen=set()
        chosen=[]
        for r in reversed(p):
            if r["key"] in seen:
                continue
            seen.add(r["key"])
            if (r["state"],r["category"],r["depot"])==("open","tea","north"):
                chosen.append(r)
        return sum(r["units"]*r["price_cents"] for r in chosen),sorted(r["seq"] for r in chosen)
    chosen=[r for r in p if r["key"]==query[2] and r["state"]=="cancelled"]
    return len(chosen),[r["seq"] for r in chosen]
