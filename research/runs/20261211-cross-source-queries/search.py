"""Small FTS5 baseline for an authored, non-operational document collection."""
import re
import sqlite3
from itertools import zip_longest

def build(docs):
    if len({d["id"] for d in docs})!=len(docs):
        raise ValueError("duplicate identity")
    db=sqlite3.connect(":memory:")
    db.execute("CREATE VIRTUAL TABLE docs USING fts5(id UNINDEXED, text, tokenize='porter unicode61')")
    db.executemany("INSERT INTO docs VALUES (?,?)",[(d["id"],d["text"]) for d in docs])
    return db

def rank(db,query,k):
    if type(k) is not int or k<0:raise ValueError("budget")
    terms=list(dict.fromkeys(re.findall(r"[^\W_]+",query.lower())))
    if not terms:return []
    match=" OR ".join('"'+x+'"' for x in terms)
    return [r[0] for r in db.execute("SELECT id FROM docs WHERE docs MATCH ? ORDER BY bm25(docs),id LIMIT ?",(match,k))]

def union(lists,k):
    out=[]
    for group in zip_longest(*lists):
        for v in group:
            if v is not None and v not in out and len(out)<k:out.append(v)
    return out

def score(ids,gold):
    hits=set(ids)&set(gold)
    return dict(hits=len(hits),complete=bool(gold) and hits==set(gold),irrelevant=len(set(ids)-hits))
