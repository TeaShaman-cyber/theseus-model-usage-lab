import unittest

from smoke import check_final, check_result


class SmokeContractTests(unittest.TestCase):
    def test_require_successful_terminal_event_and_structured_answer(self):
        session = {"type": "session", "sessionId": "s1"}
        final = {"type": "final", "sessionId": "s1", "reason": {"kind": "completed"},
                 "text": '{"status":"SMOKE_OK"}'}
        check_final([session, final], 0)
        for events, status in [([session], 0), ([session, final], 1),
                               ([session, dict(final, reason={"kind": "error"})], 0),
                               ([session, dict(final, text="")], 0),
                               ([session, dict(final, sessionId="another")], 0)]:
            with self.assertRaises(ValueError):
                check_final(events, status)

    def test_correlated_tool_output_not_assistant_echo(self):
        tool = {"role": "tool", "tool_call_id": "call_1", "content": "WITNESS -1"}
        check_result([tool], "call_1", "WITNESS -1")
        for messages in [[dict(tool, role="assistant")],
                         [dict(tool, tool_call_id="wrong")],
                         [dict(tool, content="Error")]]:
            with self.assertRaises(ValueError):
                check_result(messages, "call_1", "WITNESS -1")
