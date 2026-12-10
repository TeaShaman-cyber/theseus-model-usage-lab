import unittest
from neighborhood import expand, interleave, measure

class Tests(unittest.TestCase):
    def setUp(self):
        self.sessions={"A":{"a1":"alpha","a2":"beta"},"B":{"b1":"alpha","b2":"gamma"}}
        self.group={"text":"alpha","occurrences":[{"session_id":"A","message_id":"a1"},{"session_id":"B","message_id":"b1"}]}
    def test_expands_all_occurrences(self):
        self.assertEqual(expand([self.group],self.sessions),["a1","a2","b1","b2"])
    def test_deduplicates_sessions(self):
        self.assertEqual(expand([self.group,self.group],self.sessions),["a1","a2","b1","b2"])
    def test_incomplete_group_rejected(self):
        g=dict(self.group,occurrences=[{"session_id":"A","message_id":"a2"}])
        with self.assertRaises(ValueError): expand([g],self.sessions)
    def test_empty(self):
        self.assertEqual(expand([],self.sessions),[])
    def test_interleave_budget(self):
        a,b,c=[dict(text=x) for x in "abc"]
        self.assertEqual(interleave([a,b],[a,c],3),[a,b,c])
    def test_absence_not_proof(self):
        m=measure([],{"a1"},{"a1":"alpha"})
        self.assertFalse(m["complete"])
        self.assertEqual(m["hits"],0)
    def test_unique_text_cost(self):
        m=measure(["a1","b1","a2"],{"a1","a2"},{"a1":"alpha","b1":"alpha","a2":"beta"})
        self.assertEqual((m["hits"],m["occurrences"],m["unique_bytes"],m["read_bytes"]),(2,3,9,14))
if __name__=="__main__":unittest.main()
