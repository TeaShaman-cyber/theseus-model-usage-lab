"""Fixed historical ROI source and graph, available through bounded read-only MCP."""
import json
from evidence_workspace import create, literal, query, query_sql, run_sql
from workspace_stdio import TOOLS as LINE_TOOLS, LINE_GUIDANCE, dispatch, main, tool

TOOLS = [*LINE_TOOLS, tool('impact','Return the preselected dependency graph and exact source spans for this mutation.',{})]
NAMES = {'mcp__evidence__'+t['name'] for t in TOOLS}
GUIDANCE = 'Use impact to retrieve the pinned graph; catalog, search and read inspect the same original source. '+LINE_GUIDANCE


def prepare_db(db, role):
    from roi_transfer import ORIGINAL, SOURCE_SHA256, evidence
    create(db,ORIGINAL,SOURCE_SHA256)
    packet=json.dumps(evidence(role),sort_keys=True,ensure_ascii=False)
    run_sql(db,'CREATE TABLE impact(data JSON); INSERT INTO impact VALUES ('+literal(packet)+'::JSON)',readonly=False)
    db.chmod(0o444)


def validate_args(name,args):
    if name=='impact':
        if args!={}:raise ValueError('invalid impact arguments')
    else:
        query_sql(name,args)


def query_evidence(db,name,args):
    validate_args(name,args)
    if name!='impact':return query(db,name,args)
    row,=run_sql(db,'SELECT data FROM impact')
    data=row['data']
    return [json.loads(data) if isinstance(data,str) else data]


def dispatch_roi(request,db):
    return dispatch(request,db,tools=TOOLS,query_fn=query_evidence,instructions=GUIDANCE)


if __name__=='__main__':
    main(dispatch_roi)
