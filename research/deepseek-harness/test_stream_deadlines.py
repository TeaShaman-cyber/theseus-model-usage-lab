import unittest
from pathlib import Path


class StreamDeadlineTests(unittest.TestCase):
    def test_native_idle_budget_covers_buffered_relay_deadline(self):
        profile = Path(__file__).with_name('live.patch.yml').read_text()
        settings = [line.strip() for line in profile.splitlines()
                    if line.strip().startswith('streamIdleTimeoutMs:')]
        self.assertEqual(settings, ['streamIdleTimeoutMs: 620000'])
