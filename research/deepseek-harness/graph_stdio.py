"""Fixture-only impact tool on the trusted read-only evidence database."""
from evidence_workspace import literal, run_sql
from graph_evidence import SEED, assess, retrieve
from workspace_stdio import COMMON_GUIDANCE, dispatch, main, tool

GRAPH_GUIDANCE = (
    "Use impact for the changed symbol to retrieve candidate dependencies and QA evidence. "
    "Request symbol=entry.accept,limit=32 for the full bounded fixture closure. "
    "Inspect coverage.missing, coverage.omitted and coverage.unresolved. "
    "coverage_complete refers only to the fixture obligations, not semantic proof. "
    "A failed QA observation is evidence to inspect, not an automatic verdict. "
    + COMMON_GUIDANCE
)

TOOLS = [tool('impact', 'Return scoped dependencies, tests, missing evidence and unresolved calls for the changed symbol.',
              {'symbol': {'type': 'string', 'enum': [SEED]},
               'limit': {'type': 'integer', 'minimum': 1, 'maximum': 32}})]


def graph_query(database, name, args):
    if (name != 'impact' or not isinstance(args, dict) or set(args) != {'symbol', 'limit'}
            or args['symbol'] != SEED or type(args['limit']) is not int or not 1 <= args['limit'] <= 32):
        raise ValueError('invalid impact query')
    identity = run_sql(database, 'SELECT revision FROM nodes WHERE id='+literal(SEED)+" AND kind='function'")
    if len(identity) != 1:
        raise ValueError('missing trusted seed')
    revision = identity[0]['revision']
    rows, total = retrieve(database, revision, SEED, args['limit'])
    return [{'revision': revision, 'seed': SEED, 'rows': rows, 'total': total, 'coverage': assess(rows, total)}]


def dispatch_graph(request, database):
    return dispatch(request, database, tools=TOOLS, query_fn=graph_query, instructions=GRAPH_GUIDANCE)


if __name__ == '__main__':
    main(dispatch_graph)
