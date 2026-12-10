#!/usr/bin/env python3
import argparse
import hashlib
import importlib.util
import os
import pathlib
import sys
import tempfile
import types

parser = argparse.ArgumentParser()
parser.add_argument("checkout", type=pathlib.Path)
args = parser.parse_args()
root = args.checkout.resolve()
os.chdir(root)
sys.path.insert(0, str(root))

from session_search.corpus_store import ingest_artifact
from tests.test_corpus_store import _message, _write_capture

probe_path = root / "experiments/078-paired-lexical-semantic/probe.py"
spec = importlib.util.spec_from_file_location("probe078_adjudication", probe_path)
probe = importlib.util.module_from_spec(spec)
assert spec.loader
spec.loader.exec_module(probe)

with tempfile.TemporaryDirectory() as td:
    tmp = pathlib.Path(td)
    corpus = tmp / "corpus"
    roster_texts = [f"ordinary roster text {i}" for i in range(108)]
    extra = "ultraneedle ultraneedle unique extra text"
    messages = [
        _message(f"m{i}", text, float(i), role="assistant")
        for i, text in enumerate(roster_texts + [extra], 1)
    ]
    ingest_artifact(
        _write_capture(tmp / "capture.zip", "s", messages, complete=True, title="s"),
        corpus,
    )
    (corpus / "corpus.sqlite3").chmod(0o600)

    expected = {hashlib.sha256(t.encode()).hexdigest(): object() for t in roster_texts}
    fake = types.ModuleType("session_search.maxsim_manifest")
    fake.validate_saved_manifest = lambda manifest, generation: expected
    sys.modules["session_search.maxsim_manifest"] = fake

    roster = probe.load_roster(corpus, {})
    extra_sha = hashlib.sha256(extra.encode()).hexdigest()
    assert len(roster) == 108
    assert extra_sha not in roster

    order = probe._lexical_order(corpus, "ultraneedle", recall=False)
    assert extra_sha in order[:10]
    sizes = {k: len(v.encode()) for k, v in roster.items()}
    try:
        probe.top_metrics(order, next(iter(roster)), sizes)
    except KeyError as exc:
        assert exc.args[0] == extra_sha
    else:
        raise AssertionError("expected extra-roster KeyError")

print("SS530_EXTRA_ROSTER_CONFIRMED")
