import unittest
from http_error import summarize

class ErrorReceipt(unittest.TestCase):
    def test_bounded_error(self):
        r=summarize(b'{"error":{"code":"model_unavailable","message":"private payload"}}')
        self.assertEqual(r["provider_error_code"],"model_unavailable")
        self.assertNotIn("private payload",str(r))
    def test_unknown_error(self):
        r=summarize(b'<html>unavailable</html>')
        self.assertEqual(r["error_body_bytes"],24)
        self.assertNotIn("provider_error_code",r)
    def test_non_identifier_is_not_logged(self):
        r=summarize(b'{"error":{"code":"Bearer abc"}}')
        self.assertNotIn("provider_error_code",r)
