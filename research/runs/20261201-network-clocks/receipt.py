"""Generate bounded evidence for real socket witnesses and model agreement."""
from collections import Counter
import hashlib
import json
import unittest

from clocks import oracle_rows, sql_rows
import test_attempt


def digest(data):
    return hashlib.sha256(data).hexdigest()


def run():
    rows = oracle_rows()
    if rows != sql_rows():
        raise ValueError("model mismatch")
    encoded = json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()
    original = test_attempt.trial
    witnesses = []

    def observe(case, **options):
        outcome, seconds, raw, done = result = original(case, **options)
        witnesses.append(dict(case=case, tls=options.get("tls") is not None,
                              options={k: v for k, v in options.items() if k != "tls"},
                              outcome=outcome, seconds=round(seconds, 6),
                              bytes=len(raw), sha256=digest(raw), done=done))
        return result

    # Tests themselves supply the independent expected outcomes.
    test_attempt.trial = observe
    try:
        suite = unittest.defaultTestLoader.loadTestsFromModule(test_attempt)
        result = unittest.TextTestRunner(verbosity=1).run(suite)
    finally:
        test_attempt.trial = original
    if not result.wasSuccessful():
        raise SystemExit(1)
    return dict(model_count=len(rows), model_sha256=digest(encoded),
                counts=dict(Counter(r["outcome"] for r in rows)),
                tests=result.testsRun, witnesses=witnesses)


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True, indent=2))
