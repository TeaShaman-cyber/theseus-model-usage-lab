import unittest
from shape_context import shapes


class ShapeTest(unittest.TestCase):
    def test_literal_shape_without_values(self):
        raw = b'TOPICS = (("private", 1), ("other", 2))\nOTHER = (1, 2)\ndef build():\n    return TOPICS\n'
        self.assertEqual(shapes(raw, [[3, 4]]), [{
            'name': 'TOPICS', 'declaration': [1, 1], 'uses': [4],
            'kind': 'tuple', 'items': 2, 'row_arities': [2, 2]}])

    def test_dynamic_and_starred_not_summarized(self):
        raw = b'A = (*get_items(),)\nB = (call(),)\ndef build():\n    return A, B\n'
        self.assertEqual(shapes(raw, [[3, 4]]), [])

    def test_no_selected_reference(self):
        raw = b'A = (1, 2)\ndef build():\n    return A\n'
        self.assertEqual(shapes(raw, [[2, 2]]), [])

    def test_repeated_declaration_not_summarized(self):
        raw = b'A = (1, 2)\nA = (3,)\ndef build():\n    return A\n'
        self.assertEqual(shapes(raw, [[3, 4]]), [])
