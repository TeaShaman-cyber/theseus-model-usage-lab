import hashlib
import unittest
from unittest.mock import patch

from evidence_workspace import query_sql, validate_result

class WorkspaceTests(unittest.TestCase):
    def test_literal_search_cannot_inject_sql(self):
        term = "x'); ATTACH '/etc/passwd'; --"
        sql = query_sql("search", {"term": term})
        self.assertNotIn(term, sql)
        self.assertIn(term.encode().hex(), sql)
        self.assertIn("LIMIT 12", sql)

    def test_reject_unsupported_shape_and_range(self):
        for name,args in (("sql", {"query":"select 1"}), ("search", {"term":""}),
                          ("search", {"term":"x"*129}), ("search", {"term":"x","path":"/etc/passwd"}),
                          ("read", {"start":True,"end":2}), ("read", {"start":1,"end":22}),
                          ("read", {"start":5,"end":4}), ("catalog", {"file":"other"})):
            with self.subTest(name=name,args=args), self.assertRaises(ValueError):
                query_sql(name,args)

    def test_exact_coordinates(self):
        code = "first\nsecond\n"
        sha=hashlib.sha256(code.encode()).hexdigest()
        row={"source_sha256":sha,"line_no":2,"text":"second"}
        self.assertEqual(validate_result([row],code,sha),[row])
        for bad in (dict(row,line_no=1),dict(row,text="other"),dict(row,source_sha256="b"*64)):
            with self.assertRaises(ValueError):
                validate_result([bad],code,sha)

    def test_mcp_dispatch_rejects_unknown_tool_and_extra_arguments(self):
        from workspace_stdio import dispatch
        for name,args in (("sql",{"query":"SELECT 1"}),("catalog",{"path":"/etc/passwd"})):
            with patch("evidence_workspace.run_sql") as execute:
                response=dispatch({"method":"tools/call","params":{"name":name,"arguments":args}}, "fixture.db")
                self.assertTrue(response["isError"])
                execute.assert_not_called()

    def test_real_duckdb_readonly_fixture(self):
        import shutil
        import tempfile
        from pathlib import Path
        from evidence_workspace import DUCKDB,create,query,run_sql
        from packet import source,PINS
        if shutil.which(DUCKDB) is None:
            self.skipTest("governed DuckDB CLI not installed")
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"evidence.db"
            code=source("a")
            create(db,code,PINS["a"])
            before=db.read_bytes()
            rows=validate_result(query(db,"search",{"term":"seconds"}),code,PINS["a"])
            self.assertTrue(any("assert" in r["text"] for r in rows))
            self.assertEqual(len(query(db,"read",{"start":54,"end":60})),7)
            self.assertEqual(query(db,"search",{"term":"x'); ATTACH '/etc/passwd'; --"}),[])
            from subprocess import CalledProcessError
            with self.assertRaises(CalledProcessError):
                run_sql(db,"DELETE FROM evidence")
            self.assertEqual(db.read_bytes(),before)
