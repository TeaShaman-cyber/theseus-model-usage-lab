"""Read-only, bounded DuckDB evidence workspace for public pinned fixtures.

The caller supplies a trusted, disposable database path. Model arguments
select only named query templates, never SQL, paths, credentials or commands.
"""
import hashlib
import json
from pathlib import Path
import subprocess

DUCKDB = "/usr/local/bin/duckdb"
LINE_FIELDS = "source_sha256, line_no, text"
GUARD = "SET enable_external_access=false; SET lock_configuration=true; "
MAX_LINES = 20
MAX_SEARCH = 128
MAX_OUTPUT = 20000


class QueryArgumentError(ValueError):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def literal(text):
    return "decode(unhex('" + text.encode("utf-8").hex() + "'))"


def query_sql(name, args):
    if not isinstance(args, dict):
        raise QueryArgumentError("sql_argument_shape")
    if name == "catalog" and not args:
        return "SELECT source_sha256, count(*) AS lines FROM evidence GROUP BY source_sha256"
    if name == "search" and set(args) == {"term"}:
        term = args["term"]
        if not isinstance(term, str) or not term.strip() or len(term.encode()) > MAX_SEARCH:
            raise QueryArgumentError("sql_search_term")
        return (f"SELECT {LINE_FIELDS} FROM evidence WHERE contains(lower(text), lower({literal(term)})) "
                "ORDER BY line_no LIMIT 12")
    if name == "read" and set(args) == {"start", "end"}:
        start, end = args["start"], args["end"]
        if type(start) is not int or type(end) is not int or not 1 <= start <= end <= 10000:
            raise QueryArgumentError("sql_range")
        if end - start + 1 > MAX_LINES:
            raise QueryArgumentError("sql_range_budget")
        return f"SELECT {LINE_FIELDS} FROM evidence WHERE line_no BETWEEN {start} AND {end} ORDER BY line_no"
    raise QueryArgumentError("sql_argument_shape")


def run_sql(database, sql, *, readonly=True):
    args = [DUCKDB, "-batch", "-bail", "-json", "-no-init"]
    if readonly:
        args.append("-readonly")
        sql = GUARD + sql
    result = subprocess.run([*args, str(database), "-c", sql], capture_output=True,
                            timeout=8, check=True, env={"PATH":"/usr/bin:/bin"})
    if len(result.stdout) > MAX_OUTPUT:
        raise ValueError("evidence output exceeds budget")
    return json.loads(result.stdout or b"[]")


def create(database, code, expected_sha):
    if hashlib.sha256(code.encode()).hexdigest() != expected_sha:
        raise ValueError("source pin mismatch")
    if not code or len(code.encode()) > 12000 or Path(database).exists():
        raise ValueError("invalid fixture or existing database")
    values = ",".join(f"('{expected_sha}',{i},{literal(line)})"
                      for i,line in enumerate(code.splitlines(),1))
    run_sql(database, "CREATE TABLE evidence(source_sha256 VARCHAR, line_no INTEGER PRIMARY KEY, text VARCHAR); "
            "INSERT INTO evidence VALUES " + values, readonly=False)


def query(database, name, args):
    return run_sql(database, query_sql(name,args))


def validate_result(rows, code, sha):
    lines = code.splitlines()
    last = 0
    for row in rows:
        number = row.get("line_no")
        if (type(number) is not int or not last < number <= len(lines)
                or row.get("source_sha256") != sha or row.get("text") != lines[number-1]):
            raise ValueError("unverified evidence row")
        last = number
    return rows
