"""Follow explicit references in authored, read-only fictional documents."""
import re
from collections import deque

def expand(documents,seeds):
    queue=deque(seeds)
    seen=set()
    read=[]
    missing=[]
    while queue:
        key=queue.popleft()
        if key in seen:continue
        seen.add(key)
        body=documents.get(key)
        if body is None:
            missing.append(key)
            continue
        read.append(key)
        queue.extend(re.findall(r"See document ([A-Z][A-Z0-9-]*)\.",body))
    return read,missing
