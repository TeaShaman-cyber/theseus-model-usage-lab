"""Read-only expansion from source-linked candidates over a frozen fictional corpus."""
from itertools import zip_longest

def interleave(a,b,k):
    out=[];seen=set()
    for pair in zip_longest(a,b):
        for g in pair:
            if g is not None and g["text"] not in seen and len(out)<k:
                seen.add(g["text"]);out.append(g)
    return out

def expand(groups,sessions):
    seen=set();out=[]
    for g in groups:
        for o in g["occurrences"]:
            sid,mid=o["session_id"],o["message_id"]
            if sessions[sid][mid]!=g["text"]:raise ValueError("identity mismatch")
            if sid not in seen:
                seen.add(sid);out.extend(sessions[sid])
    return out

def direct(groups):
    return list(dict.fromkeys(o["message_id"] for g in groups for o in g["occurrences"]))

def measure(ids,gold,texts):
    ids=set(ids);gold=set(gold);hits=ids&gold
    return dict(hits=len(hits),complete=bool(gold) and hits==gold,
                occurrences=len(ids),irrelevant=len(ids-gold),
                unique_bytes=sum(len(t.encode()) for t in {texts[i] for i in ids}),
                read_bytes=sum(len(texts[i].encode()) for i in ids))
