import unittest

from reviewer.packet import packet
from reviewer.pilot import (
    direct_context, fixtures, make_case, summarize, MAX_INPUT, MAX_OUTPUT,
)


class PilotTests(unittest.TestCase):
    def test_cp01_matched_cases(self):
        cases = fixtures()
        self.assertEqual(len({row.id for row in cases}), 6)
        for i in range(0, len(cases), 2):
            positive, negative = cases[i:i + 2]
            a, b = (make_case(row, "a" * 40) for row in (positive, negative))
            self.assertEqual((a.gold, b.gold), ("BUG", "CLEAN"))
            self.assertEqual(packet(a, "raw", 8192), packet(b, "raw", 8192))
            self.assertNotEqual(packet(a, "enriched", 8192), packet(b, "enriched", 8192))

    def test_cp01_direct_caller_is_required_and_unique(self):
        for source in (
            "def f(x):\n    return x\n",
            "def g(x):\n    return f(x)\n",
            "def f(x):\n    return x\ndef g(x):\n    return f(x)\ndef h(x):\n    return f(x)\n",
        ):
            with self.subTest(source=source), self.assertRaises(ValueError):
                direct_context(source, "f")

    def completed_rows(self):
        return [
            dict(id=case.id, mode=mode, raw=case.gold, finish="EOS",
                 input_ids=[1, 2], output_ids=[3], seconds=0.1)
            for case in fixtures() for mode in ("raw", "enriched")
        ]

    def test_cp03_evaluation(self):
        rows = self.completed_rows()
        rows[0]["raw"] = "UNKNOWN"
        rows[1]["finish"] = "LIMIT"
        result = summarize(fixtures(), rows)
        self.assertEqual(result["raw"], dict(tp=2, tn=3, fp=0, fn=0, abstained=1, invalid=0))
        self.assertEqual(result["enriched"], dict(tp=2, tn=3, fp=0, fn=0, abstained=0, invalid=1))

    def test_cp03_reject_missing_duplicate_unknown_or_over_budget(self):
        good = self.completed_rows()
        for rows in (good[:-1], good + [good[0]],
                     [{**good[0], "id": "unknown"}, *good[1:]],
                     [{**good[0], "mode": "other"}, *good[1:]],
                     [{**good[0], "input_ids": [1] * (MAX_INPUT + 1)}, *good[1:]],
                     [{**good[0], "output_ids": [1] * (MAX_OUTPUT + 1)}, *good[1:]],
                     [{**good[0], "seconds": float("nan")}, *good[1:]]):
            with self.subTest(size=len(rows)), self.assertRaises(ValueError):
                summarize(fixtures(), rows)

    def test_cp03_receipt_replay_identity_and_summary(self):
        import contextlib
        import io
        import json
        import os
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from reviewer.pilot import MODEL, REVISION, WEIGHT_SHA, fixture_sha, verify

        revision = "b" * 40
        cases = fixtures()
        rows = self.completed_rows()
        good = dict(schema="theseus.cpu-reviewer.v1", source_sha=revision, model=MODEL,
                    revision=REVISION, files={"model.safetensors": WEIGHT_SHA},
                    fixture_sha256=fixture_sha(cases), device="cpu", dtype="float32",
                    max_input=MAX_INPUT, max_output=MAX_OUTPUT, rows=rows,
                    summary=summarize(cases, rows))
        with tempfile.TemporaryDirectory() as directory, \
                patch.dict(os.environ, {"RUNNER_TEMP": directory}), \
                patch("reviewer.pilot.source_sha", return_value=revision):
            target = Path(directory, "reviewer-receipt")
            target.mkdir()
            path = target / "receipt.json"
            path.write_text(json.dumps(good))
            with contextlib.redirect_stdout(io.StringIO()) as stdout:
                verify()
            self.assertEqual(json.loads(stdout.getvalue()), good["summary"])
            for field, value in (
                ("schema", "other"), ("source_sha", "c" * 40), ("model", "other"),
                ("revision", "other"), ("files", {}), ("fixture_sha256", "other"),
                ("device", "gpu"), ("dtype", "float16"), ("max_input", 0),
                ("max_output", 0), ("summary", {}),
            ):
                with self.subTest(field=field), self.assertRaises(ValueError):
                    path.write_text(json.dumps({**good, field: value}))
                    verify()

    def test_cp03_reject_symlink_receipt_directory(self):
        import os
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from reviewer.pilot import receipt_path

        with tempfile.TemporaryDirectory() as directory, \
                patch.dict(os.environ, {"RUNNER_TEMP": directory}):
            root = Path(directory)
            (root / "other").mkdir()
            (root / "reviewer-receipt").symlink_to(root / "other", target_is_directory=True)
            with self.assertRaises(ValueError):
                receipt_path()

    def test_cp04_materialized_snapshot_reuses_bytes_without_fetch(self):
        import hashlib
        import tempfile
        from pathlib import Path
        from unittest.mock import Mock
        from reviewer.pilot import materialized_snapshot

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / 'source'
            source.mkdir()
            (source / 'config.json').write_bytes(b'config')
            (root / 'weights').write_bytes(b'weights')
            (source / 'model.safetensors').symlink_to(root / 'weights')
            pins = {name: hashlib.sha256((source / name).read_bytes()).hexdigest()
                    for name in ('config.json', 'model.safetensors')}
            fetch = Mock(return_value=source)
            path = root / 'snapshot'
            self.assertEqual(materialized_snapshot(path, fetch, pins), path)
            self.assertFalse((path / 'model.safetensors').is_symlink())
            self.assertEqual(materialized_snapshot(path, fetch, pins), path)
            fetch.assert_called_once()
            (path / 'model.safetensors').unlink()
            with self.assertRaises(ValueError):
                materialized_snapshot(path, fetch, pins)
            fetch.assert_called_once()

    def test_cp04_corrupt_cold_snapshot_not_published(self):
        import hashlib
        import tempfile
        from pathlib import Path
        from reviewer.pilot import materialized_snapshot

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / 'source'
            source.mkdir()
            (source / 'model.safetensors').write_bytes(b'bad')
            pins = {'model.safetensors': hashlib.sha256(b'good').hexdigest()}
            path = root / 'snapshot'
            with self.assertRaises(ValueError):
                materialized_snapshot(path, lambda: source, pins)
            self.assertFalse(path.exists())
