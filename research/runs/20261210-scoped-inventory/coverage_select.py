"""Conservative source-role coverage on a declared fictional inventory."""
def select(rows,scopes,roles):
    if len({r["id"] for r in rows})!=len(rows):
        raise ValueError("duplicate document identity")
    if len(set(scopes))!=len(scopes) or not roles or len(set(roles))!=len(roles):
        raise ValueError("invalid scope or role")
    relevant=[r for r in rows if r["scope"] in scopes and r["role"] in roles]
    ids=[r["id"] for r in relevant if r["available"]]
    if len(scopes)!=1:
        return ids,"NEED_SCOPE"
    if any(not r["available"] for r in relevant) or set(r["role"] for r in relevant)!=set(roles):
        return ids,"NEED_ARCHIVE"
    return ids,"COVERED"
