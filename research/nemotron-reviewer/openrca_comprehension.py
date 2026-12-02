"""Frozen synthetic OpenRCA #155 comprehension benchmark (no tools)."""
import json
from openrca_fixture.cpu_comprehension import fixtures, requests, score, compact_json


def roster():
    return [dict(req, case=f"openrca:{req['id']}:{req['arm']}") for req in requests(fixtures())]


def benchmark_request(case):
    for req in roster():
        if req['case']==case:
            return req
    raise ValueError('unknown frozen comprehension case')


def benchmark_fixture(case):
    req=benchmark_request(case)
    return next(row for row in fixtures() if row['id']==req['id'])


def benchmark_wire(model,case):
    from family_calibration import PROFILES
    req=benchmark_request(case)
    return json.dumps({**PROFILES[model],'messages':req['messages'],
                       'stream':True,'stream_options':{'include_usage':True},
                       'temperature':1,'top_p':.95,
                       'response_format':{'type':'json_object'}}).encode()


def benchmark_source(case):
    req=benchmark_request(case)
    return benchmark_fixture(case)[req['arm']]


def benchmark_task(case):
    return compact_json(benchmark_request(case)['messages'])


def benchmark_score(case,raw):
    return score(benchmark_fixture(case),raw)
