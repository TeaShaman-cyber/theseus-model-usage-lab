import unittest
from evidence import summarize

class Projection(unittest.TestCase):
    def test_group_by_language_and_root_without_verdict(self):
        tree={"session_search/x.py","scripts/a.py","scripts/b.py","functions/x.mjs"}
        py="SF:session_search/x.py\nDA:1,1\nend_of_record\nSF:scripts/a.py\nDA:1,0\nend_of_record\nSF:scripts/b.py\nDA:1,0\nend_of_record\n"
        js="SF:x.mjs\nDA:1,1\nend_of_record\n"
        report=[{"language":"python","path":"session_search/x.py","crap":1},{"language":"typescript","path":"functions/x.mjs","crap":1}]
        rows=summarize(tree,py,js,report)
        self.assertEqual(rows,[{"language":"python","root":"scripts","tracked_source_files":2,"lcov_files":2,"report_files":0,"report_units":0,"unknown_units":0},
          {"language":"python","root":"session_search","tracked_source_files":1,"lcov_files":1,"report_files":1,"report_units":1,"unknown_units":0},
          {"language":"typescript","root":"functions","tracked_source_files":1,"lcov_files":1,"report_files":1,"report_units":1,"unknown_units":0}])
    def test_duplicate_lcov_records_not_double_counted(self):
        rows=summarize({"scripts/a.py"},"SF:scripts/a.py\nend_of_record\n"*2,"",[])
        self.assertEqual(rows[0]["lcov_files"],1)
    def test_reject_untracked_coverage_path(self):
        with self.assertRaises(ValueError): summarize(set(),"SF:outside.py\nend_of_record\n","",[])
    def test_report_rows_count_units_not_files(self):
        rows=summarize({"scripts/a.py"},"","",[{"language":"python","path":"scripts/a.py","crap":None}]*2)
        self.assertEqual((rows[0]["report_files"],rows[0]["report_units"],rows[0]["unknown_units"]),(1,2,2))
if __name__=="__main__":unittest.main()
