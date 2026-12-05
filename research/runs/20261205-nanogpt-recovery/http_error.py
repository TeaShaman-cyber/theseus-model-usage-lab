"""Small bounded diagnostic projection; never retain provider message/request text."""
import hashlib
import json
import re

def summarize(raw):
    out={"error_body_bytes":len(raw),"error_body_sha256":hashlib.sha256(raw).hexdigest()}
    try:
        error=json.loads(raw).get("error")
    except (ValueError,AttributeError):
        return out
    if isinstance(error,dict):
        for key in ("code","type"):
            value=error.get(key)
            if isinstance(value,str) and re.fullmatch(r"[a-zA-Z0-9_.-]{1,48}",value) and not re.search(r"(?i)(?:sk-|gh[pousr]_|nvapi-|token|secret|key)",value):
                out["provider_error_"+key]=value
    return out
