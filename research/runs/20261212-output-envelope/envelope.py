"""Research-only output framing adapter. No changes to the review validator."""
import re
from repository_review import assess

def assess_envelope(raw,sources,targets,observed):
    if not isinstance(raw,str):
        raise ValueError("review must be text")
    body=raw.strip()
    encoding="RAW_JSON"
    fenced=re.fullmatch(r"```json\r?\n(.*?)\r?\n```",body,re.DOTALL)
    if fenced:
        body=fenced[1]
        encoding="JSON_FENCE"
    return dict(encoding=encoding,review=assess(body,sources,targets,observed))
