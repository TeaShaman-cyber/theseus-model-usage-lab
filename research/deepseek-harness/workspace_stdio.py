"""Tiny stdio MCP fixture adapter; not a general-purpose MCP server."""
import json
from pathlib import Path
import sys
import subprocess

from evidence_workspace import query

PROTOCOLS = {"2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25"}

def tool(name, description, properties):
    return {"name":name, "description":description,
            "inputSchema":{"type":"object","properties":properties,
                           "required":list(properties),"additionalProperties":False},
            "annotations":{"readOnlyHint":True,"destructiveHint":False,"openWorldHint":False}}

TOOLS = [
    tool("catalog","List the pinned source identity and number of lines.",{}),
    tool("search","Find up to twelve lines containing a literal term (case-insensitive).",
         {"term":{"type":"string","minLength":1,"maxLength":128}}),
    tool("read","Read an inclusive 1-based line range. end must be >= start and end-start+1 <= 20. For larger ranges use separate calls.",
         {"start":{"type":"integer","minimum":1,"maximum":10000,"description":"First line, inclusive (1-based)."},
          "end":{"type":"integer","minimum":1,"maximum":10000,"description":"Last line, inclusive; at most start+19."}}),
]


def dispatch(request, database, *, tools=TOOLS, query_fn=query):
    method=request.get("method")
    params=request.get("params",{})
    if method=="initialize":
        version=params.get("protocolVersion")
        return {"protocolVersion":version if version in PROTOCOLS else "2025-11-25",
                "capabilities":{"tools":{}},"serverInfo":{"name":"reviewer-evidence","version":"0.1.0"}}
    if method=="ping":
        return {}
    if method=="tools/list":
        return {"tools":tools}
    if method=="tools/call":
        try:
            rows=query_fn(database,params.get("name"),params.get("arguments",{}))
            return {"content":[{"type":"text","text":json.dumps(rows,ensure_ascii=False)}]}
        except (ValueError,OSError,subprocess.SubprocessError):
            return {"content":[{"type":"text","text":"Evidence query rejected"}],"isError":True}
    raise ValueError("unsupported method")


def main(dispatcher=dispatch):
    if len(sys.argv)!=2:
        raise SystemExit(2)
    database=Path(sys.argv[1]).resolve(strict=True)
    for line in sys.stdin:
        if len(line)>65536:
            raise SystemExit(2)
        request=json.loads(line)
        if "id" not in request:
            continue
        response={"jsonrpc":"2.0","id":request["id"]}
        try:
            response["result"]=dispatcher(request,database)
        except (ValueError,TypeError):
            response["error"]={"code":-32602,"message":"Unsupported request"}
        print(json.dumps(response,ensure_ascii=False),flush=True)

if __name__=="__main__":
    main()
