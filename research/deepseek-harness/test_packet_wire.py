import unittest
from packet_keyless import has_packet

class PacketWireTests(unittest.TestCase):
    def test_text_or_text_block(self):
        for content in ("exact packet", [{"type":"text","text":"exact packet"}]):
            self.assertTrue(has_packet([{"role":"user","content":content}], "exact packet"))

    def test_reject_wrong_role_non_text_or_split(self):
        for msg in (
            {"role":"system","content":"exact packet"},
            {"role":"user","content":[{"type":"image","text":"exact packet"}]},
            {"role":"user","content":[{"type":"text","text":"exact "},{"type":"text","text":"packet"}]},
            {"role":"user","content":[{"type":"text","text":"exact packe"}]},
        ):
            self.assertFalse(has_packet([msg], "exact packet"))
