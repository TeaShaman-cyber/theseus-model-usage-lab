"""Read-only projection of the single frozen public historical calibration packet."""
import hashlib
import json
from pathlib import Path

from evidence_workspace import literal, run_sql
from workspace_stdio import COMMON_GUIDANCE, dispatch, main, tool

PIN = '2d320e1e68142371f82e33d434672a1f054633808dbab800c3d6097527c5a541'
GUIDANCE = (
    'Call impact with an empty object to obtain the frozen revision-scoped evidence packet. '
    'Review the complete target and relevant dependency/test excerpts. '
    'Use segment path/start/end and source_sha256 to locate findings; '
    'the graph contains candidate links, not proven call resolution or test coverage. '
    'completeness and qa_coverage are UNKNOWN; unresolved references and omitted module '
    'context may matter. Do not claim whole-PR coverage. '
    + COMMON_GUIDANCE
)
TOOLS = [tool('impact','Return the frozen target-file calibration packet with source coordinates, candidate dependencies and unresolved calls. No arguments.',{})]


def materialize(db, source):
    raw = Path(source).read_bytes()
    if hashlib.sha256(raw).hexdigest() != PIN or Path(db).exists():
        raise ValueError('packet pin mismatch or database exists')
    run_sql(db, 'CREATE TABLE packet(data JSON); INSERT INTO packet VALUES ('
            + literal(raw.decode()) + '::JSON)', readonly=False)


def query_packet(db, name, args):
    if name != 'impact' or args != {}:
        raise ValueError('unsupported packet query')
    rows = run_sql(db, 'SELECT data FROM packet')
    if len(rows) != 1:
        raise ValueError('invalid packet count')
    data = rows[0]['data']
    if isinstance(data,str):
        data=json.loads(data)
    raw=json.dumps(data,sort_keys=True,separators=(',',':'),ensure_ascii=False)+'\n'
    if hashlib.sha256(raw.encode()).hexdigest()!=PIN:
        raise ValueError('packet identity mismatch')
    return [data]


def dispatch_packet(request, db):
    return dispatch(request,db,tools=TOOLS,query_fn=query_packet,instructions=GUIDANCE)


if __name__ == '__main__':
    main(dispatch_packet)
