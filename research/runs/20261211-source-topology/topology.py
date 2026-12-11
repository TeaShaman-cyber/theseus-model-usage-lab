"""Counterfactual source grouping; text and original identities remain unchanged."""
def partition(sessions,kind):
    ids=[i for s in sessions.values() for i in s]
    if len(set(ids))!=len(ids):raise ValueError("duplicate identity")
    if kind=="original":return {k:dict(v) for k,v in sessions.items()}
    if kind=="singleton":return {i:{i:t} for s in sessions.values() for i,t in s.items()}
    if kind=="split":
        out={}
        for sid,s in sessions.items():
            for j,(i,t) in enumerate(s.items()):
                out.setdefault(sid+":"+str(j%2),{})[i]=t
        return out
    if kind=="rotated":
        triples=[sid for sid,s in sessions.items() if len(s)==3]
        out={k:dict(v) for k,v in sessions.items()}
        for j,sid in enumerate(triples):
            own=list(sessions[sid].items())
            other=list(sessions[triples[(j+1)%len(triples)]].items())
            out[sid]=dict([own[0],other[1],own[2]])
        return out
    raise ValueError("unknown grouping")

def rebind(groups,sessions):
    out=[]
    for g in groups:
        occ=[dict(session_id=sid,message_id=i) for sid,s in sessions.items() for i,t in s.items() if t==g["text"]]
        if not occ:raise ValueError("unknown text")
        out.append(dict(text=g["text"],occurrences=occ))
    return out

def diversified(groups,k):
    seen=set();out=[]
    for g in groups:
        if len(out)>=k:break
        sources={o["session_id"] for o in g["occurrences"]}
        if sources-seen:
            out.append(g);seen.update(sources)
    return out
