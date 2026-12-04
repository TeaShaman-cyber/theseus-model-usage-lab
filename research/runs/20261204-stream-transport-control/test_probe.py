import io
import json
import unittest

from probe import collect


def fixture(finish="stop", done=True):
    events = [
        {"choices": [{"index": 0, "delta": {"reasoning_content": "scratch-marker"}}]},
        {"choices": [{"index": 0, "delta": {"content": '{"findings":[],'}}]},
        {"choices": [{"index": 0, "delta": {"content": '"assessment":"OK"}'}, "finish_reason": finish}]},
        {"choices": [], "usage": {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30}},
    ]
    return io.BytesIO(b"".join(b"data: " + json.dumps(e).encode() + b"\n\n" for e in events)
                      + (b"data: [DONE]\n\n" if done else b""))


class ProjectionTest(unittest.TestCase):
    def test_complete_final_and_usage_only(self):
        row = {}
        collect(fixture(), row, lambda: 1.0)
        self.assertEqual(json.loads(row["final_content"])["findings"], [])
        self.assertTrue(row["complete"])
        self.assertEqual(row["usage"]["total_tokens"], 30)
        self.assertNotIn("scratch-marker", json.dumps(row))

    def test_missing_terminal_is_not_complete(self):
        row = {}
        with self.assertRaises(ValueError):
            collect(fixture(done=False), row, lambda: 1.0)
        self.assertNotIn("final_content", row)

    def test_length_is_not_complete(self):
        row = {}
        with self.assertRaises(ValueError):
            collect(fixture(finish="length"), row, lambda: 1.0)
        self.assertNotIn("final_content", row)
