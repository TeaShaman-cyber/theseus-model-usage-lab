import unittest

from stateful_controls import apply_native_diff


class StatefulControlsTests(unittest.TestCase):
    def test_native_patch_targets_only_named_function(self):
        source = 'def first():\n    return 1\n\ndef second():\n    return 1\n'
        patch = '# forum_state.x_second__mutmut_1: survived\n--- forum_state.py\n+++ forum_state.py\n@@ -1,2 +1,2 @@\n def second():\n-    return 1\n+    return 2\n'
        self.assertEqual(apply_native_diff(source, patch), source.replace('second():\n    return 1', 'second():\n    return 2'))
        with self.assertRaises(ValueError):
            apply_native_diff(source, patch.replace(': survived', ': killed'))
        with self.assertRaises(ValueError):
            apply_native_diff(source, patch.replace('-    return 1', '-    return 3'))
