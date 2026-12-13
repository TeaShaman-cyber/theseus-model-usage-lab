import unittest
from kv_control import compare_logits, cache_bytes

class TensorStub:
    def __init__(self, count, size):
        self.count, self.size = count, size
    def numel(self):
        return self.count
    def element_size(self):
        return self.size

class KVControlTest(unittest.TestCase):
    def test_equivalent_and_changed_logits(self):
        self.assertTrue(compare_logits([1., 3.], [1.0001, 3.])["equivalent"])
        self.assertFalse(compare_logits([1., 3.], [3., 1.])["equivalent"])

    def test_different_argmax_is_not_equivalent_even_with_small_error(self):
        self.assertFalse(compare_logits([1., 1.0001], [1.0001, 1.])["equivalent"])

    def test_invalid_logits_fail_closed(self):
        for left, right in [([], []), ([1.], [1., 2.]), ([float("nan")], [1.])]:
            with self.assertRaises(ValueError):
                compare_logits(left, right)

    def test_logical_tensor_bytes(self):
        self.assertEqual(cache_bytes([(TensorStub(12, 4), TensorStub(12, 4)),
                                      (TensorStub(8, 2), TensorStub(8, 2))]), 128)
        with self.assertRaises(ValueError):
            cache_bytes([])
