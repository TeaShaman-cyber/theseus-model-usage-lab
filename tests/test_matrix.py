import hashlib
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from reviewer.matrix import (
    ARMS, ROSTER, Model, decode, matrix_prompt, replay, verify_file, cached_weights,
)
from reviewer.pilot import fixtures, MAX_INPUT


class MatrixTests(unittest.TestCase):
    def test_rm01_exact_file_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp, "weights")
            p.write_bytes(b"abc")
            model = Model("org/repo", "a" * 40, "test.gguf", 3,
                          hashlib.sha256(b"abc").hexdigest())
            verify_file(p, model)
            p.write_bytes(b"abd")
            with self.assertRaises(ValueError):
                verify_file(p, model)
        self.assertGreaterEqual(len(ROSTER), 5)
        self.assertIn("phi3", ROSTER)
        self.assertIn("granite", ROSTER)

    def test_rm02_mapping_and_prompt_isolation(self):
        self.assertEqual(decode("forward", "A", "stop"), "BUG")
        self.assertEqual(decode("reverse", "A", "stop"), "CLEAN")
        for arm in ("forward", "reverse"):
            self.assertEqual(decode(arm, "C", "stop"), "UNKNOWN")
            self.assertIsNone(decode(arm, "A", "length"))
            self.assertIsNone(decode(arm, "A because", "stop"))
        a, b = fixtures()[:2]
        for formulation in ("original", "forward", "reverse"):
            x = matrix_prompt(a, "a" * 40, "raw", formulation)
            y = matrix_prompt(b, "a" * 40, "raw", formulation)
            self.assertEqual(x, y)
            self.assertNotIn(a.id, x)
            self.assertNotIn('"gold"', x)

    def rows(self):
        return [
            dict(id=c.id, mode=mode, formulation=form, raw="C" if form != "original" else "UNKNOWN",
                 finish="stop", input_tokens=10, output_tokens=1, seconds=0.1)
            for c in fixtures() for mode, form in ARMS
        ]

    def test_rm03_complete_inventory(self):
        good = self.rows()
        result = replay(fixtures(), good)
        self.assertEqual(len(result), 6)
        self.assertTrue(all(x["abstained"] == 6 for x in result.values()))
        for rows in (good[:-1], good + [good[0]],
                     [{**good[0], "input_tokens": MAX_INPUT + 1}, *good[1:]],
                     [{**good[0], "id": "wrong"}, *good[1:]]):
            with self.assertRaises(ValueError):
                replay(fixtures(), rows)

    def test_cached_weights_reuses_verified_bytes(self):
        model = Model("org/repo", "a" * 40, "test.gguf", 3, hashlib.sha256(b"abc").hexdigest())
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch("reviewer.matrix.download_weights", side_effect=lambda m, p: p.write_bytes(b"abc")) as fetch:
                first = cached_weights(model, root)
                self.assertEqual(first.read_bytes(), b"abc")
                self.assertEqual(cached_weights(model, root), first)
                fetch.assert_called_once()
                first.write_bytes(b"bad")
                with self.assertRaises(ValueError):
                    cached_weights(model, root)
                fetch.assert_called_once()

    def test_failed_download_is_not_cached(self):
        model = Model("org/repo", "a" * 40, "test.gguf", 3, hashlib.sha256(b"abc").hexdigest())
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch("reviewer.matrix.download_weights", side_effect=lambda m, p: p.write_bytes(b"bad")):
                with self.assertRaises(ValueError):
                    cached_weights(model, root)
                self.assertFalse((root / model.sha256 / "weights.gguf").exists())
