"""Scoped metadata projection relative to an independently supplied inventory."""
import hashlib
import json
from coverage_select import select

def digest(rows):
    return hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(",",":"),
                                     ensure_ascii=False).encode()).hexdigest()

def project(rows,scopes,roles):
    _,status=select(rows,scopes,roles)
    return dict(schema="scoped-inventory-v1",inventory_digest=digest(rows),
                scopes=list(scopes),roles=list(roles),coverage=status,
                records=[dict(r) for r in rows if r["scope"] in scopes and r["role"] in roles])

def verify(authority,scopes,roles,packet):
    # External caller supplies the current authority and requested scope.
    # This is not validation of the real-world completeness of that authority.
    try:
        return project(authority,scopes,roles)==packet
    except (ValueError,TypeError,KeyError):
        return False
